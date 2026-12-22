import json
import unittest
from array import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from invox.product_retrieval import RetrievalError, build_gallery, load_gallery
from invox.product_retrieval.dinov2 import DIMENSION
from invox.product_retrieval.faiss_index import FlatIndex


def encode(photo: bytes) -> array[float]:
    return (
        array("f", [1, 0] + [0] * (DIMENSION - 2))
        if photo == b"front"
        else array("f", [0, 1] + [0] * (DIMENSION - 2))
    )


class GalleryTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.catalog = root / "catalog.json"
        self.output = root / "gallery"
        self.manifest = self.output / "manifest.json"
        self.rows = [
            {"product_id": "a", "reference_id": "one", "path": "front"},
            {"product_id": "b", "reference_id": "two", "path": "back"},
        ]
        (root / "front").write_bytes(b"front")
        (root / "back").write_bytes(b"back")
        self.write_catalog("v1")
        self.encoder = self.enterContext(
            patch("invox.product_retrieval.gallery.Dinov2Encoder")
        ).return_value
        self.encoder.encode.side_effect = encode
        build_gallery(self.catalog, self.output)
        self.document = json.loads(self.manifest.read_bytes())
        self.snapshot = self.output / self.document["snapshot"]

    def write_catalog(self, gallery_id: str) -> None:
        self.catalog.write_text(json.dumps({"gallery_id": gallery_id, "references": self.rows}))

    def test_round_trip_maps_rows_to_original_photo_bytes(self) -> None:
        (self.catalog.parent / "back").unlink()
        loaded = load_gallery(self.output)
        winner = loaded.retrieve(b"back", limit=1).candidates[0]
        self.assertEqual(
            (winner.product_id, winner.reference_id, winner.similarity), ("b", "two", 1.0)
        )
        self.assertEqual(loaded.reference_path("two").read_bytes(), b"back")
        self.assertEqual(self.encoder.encode.call_count, 3)

    def test_bad_catalog_does_not_replace_existing_gallery(self) -> None:
        for bad, code in (
            ({"path": "missing"}, "missing_reference"),
            ({"product_id": " "}, "invalid_manifest"),
            ({"reference_id": "one"}, "invalid_manifest"),
        ):
            with self.subTest(bad=bad):
                self.rows[1] = {"product_id": "b", "reference_id": "two", "path": "back", **bad}
                self.write_catalog("v2")
                with self.assertRaises(RetrievalError) as error:
                    build_gallery(self.catalog, self.output)
                self.assertEqual(error.exception.code, code)
                self.assertEqual(load_gallery(self.output).gallery_id, "v1")

    def test_incompatible_metadata(self) -> None:
        for field, value in (
            ("format_version", True),
            ("format_version", 2),
            ("dimension", 768),
            ("checkpoint", "different"),
            ("preprocessing_version", "other"),
            ("index_type", "IndexFlatL2"),
        ):
            self.manifest.write_text(json.dumps({**self.document, field: value}))
            with self.subTest(field=field), self.assertRaises(RetrievalError) as error:
                load_gallery(self.output)
            self.assertEqual(error.exception.code, "incompatible_gallery")

    def test_malformed_or_reordered_mapping(self) -> None:
        self.document["references"].reverse()
        for data in (
            b"broken",
            b"[]",
            b'{"gallery_id": "v1"}',
            json.dumps(self.document).encode(),
        ):
            self.manifest.write_bytes(data)
            with self.assertRaises(RetrievalError):
                load_gallery(self.output)

    def test_missing_and_altered_photos(self) -> None:
        photo = self.output / self.document["references"][0]["path"]
        photo.write_bytes(b"changed")
        with self.assertRaises(RetrievalError):
            load_gallery(self.output)
        photo.unlink()
        with self.assertRaises(RetrievalError):
            load_gallery(self.output)

    def test_reject_truncated_and_swapped_indexes_before_native_load(self) -> None:
        index = self.snapshot / "index.faiss"
        other = FlatIndex(DIMENSION)
        other.add(encode(b"back"))
        other.add(encode(b"front"))
        with patch.object(FlatIndex, "load") as native:
            for data in (index.read_bytes()[:-1], other.dump()):
                index.write_bytes(data)
                with self.assertRaises(RetrievalError):
                    load_gallery(self.output)
            native.assert_not_called()

    def test_failed_publish_preserves_previous_gallery_and_allows_retry(self) -> None:
        self.write_catalog("v2")
        with (
            patch.object(Path, "replace", side_effect=OSError("interrupted")),
            self.assertRaises(RetrievalError),
        ):
            build_gallery(self.catalog, self.output)
        self.assertEqual(load_gallery(self.output).retrieve(b"front").gallery_id, "v1")
        self.assertEqual(build_gallery(self.catalog, self.output), "v2")
        self.assertEqual(load_gallery(self.output).gallery_id, "v2")

    def test_reader_keeps_original_snapshot_across_concurrent_rebuild(self) -> None:
        started, proceed = Event(), Event()

        def pause(photo: bytes) -> array[float]:
            started.set()
            if not proceed.wait(timeout=10):
                raise TimeoutError("Reader never observed old version")
            return encode(photo)

        self.write_catalog("v2")
        (self.catalog.parent / "front").write_bytes(b"changed")
        self.encoder.encode.side_effect = pause
        with ThreadPoolExecutor(max_workers=1) as worker:
            publishing = worker.submit(build_gallery, self.catalog, self.output)
            try:
                self.assertTrue(started.wait(timeout=10))
                old = load_gallery(self.output)
            finally:
                proceed.set()
            self.assertEqual(publishing.result(), "v2")
        self.assertEqual(old.gallery_id, "v1")
        self.assertEqual(old.reference_path("one").read_bytes(), b"front")
        self.assertEqual(
            load_gallery(self.output).reference_path("one").read_bytes(), b"changed"
        )
