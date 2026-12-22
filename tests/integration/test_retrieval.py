"""Use the pinned weights, native CPU index and public entry points."""

import json
import math
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from invox.product_retrieval import RetrievalError
from invox.product_retrieval.dinov2 import Dinov2Encoder
from invox.product_retrieval.weights import model_directory
from tests.cli import cli


class RetrievalIntegration(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory()))
        self.gallery = root / "gallery"
        self.catalog = root / "catalog.json"
        self.jpeg = root / "photo.jpg"
        self.png = root / "photo.png"
        photo = Image.new("RGB", (300, 400), "navy")
        photo.paste("white", (50, 100, 250, 150))
        photo.save(self.jpeg)
        photo.save(self.png)
        self.reference = {"product_id": "coat", "reference_id": "front", "path": self.jpeg.name}

    def build(self, rows: list[dict[str, str]], *, status: int = 0) -> None:
        self.catalog.write_text(json.dumps({"gallery_id": "test", "references": rows}))
        result = cli(
            "build-gallery", "--manifest", self.catalog, "--output", self.gallery, status=status
        )
        if status:
            self.assertEqual(result["error"]["code"], "missing_reference")
        else:
            self.assertEqual(result, {"schema_version": 1, "gallery_id": "test"})

    def query_error(self, image: Path, code: str, *options: str) -> None:
        result = cli("query", "--gallery", self.gallery, "--image", image, *options, status=1)
        self.assertEqual(set(result), {"schema_version", "error"})
        self.assertEqual(result["error"]["code"], code)
        self.assertTrue(result["error"]["message"])

    def test_real_embeddings_are_repeatable_and_normalized(self) -> None:
        encoder = Dinov2Encoder()
        data = self.jpeg.read_bytes()
        vector = encoder.encode(data)
        self.assertEqual((len(vector), vector.typecode, vector.itemsize), (384, "f", 4))
        self.assertAlmostEqual(math.hypot(*vector), 1, places=5)
        self.assertLess(math.dist(vector, encoder.encode(data)), 1e-5)

    def test_corrupt_weights_fail_closed(self) -> None:
        directory = model_directory()
        with TemporaryDirectory() as tmp, patch.dict(os.environ, INVOX_MODEL_DIR=tmp):
            (Path(tmp) / "config.json").write_bytes((directory / "config.json").read_bytes())
            (Path(tmp) / "model.safetensors").write_bytes(b"corrupt")
            with self.assertRaises(RetrievalError) as error:
                Dinov2Encoder().encode(self.png.read_bytes())
            self.assertEqual(error.exception.code, "model_unavailable")

    def test_cli_build_jpeg_query_png(self) -> None:
        self.build([self.reference])
        self.jpeg.unlink()
        self.build([self.reference], status=1)
        result = cli("query", "--gallery", self.gallery, "--image", self.png, "--limit", "20")
        self.assertEqual(set(result), {"gallery_id", "schema_version", "candidates"})
        self.assertEqual(result["gallery_id"], "test")
        (hit,) = result["candidates"]
        self.assertEqual(set(hit), {"product_id", "reference_id", "similarity"})
        self.assertEqual((hit["product_id"], hit["reference_id"]), ("coat", "front"))
        self.assertGreater(hit["similarity"], 0.9)

    def test_cli_reports_unresolvable_gallery(self) -> None:
        self.gallery.symlink_to(self.gallery)
        self.query_error(self.png, "invalid_gallery")

    def test_cli_rejects_truncated_exif(self) -> None:
        self.build([])
        Image.new("RGB", (8, 8)).save(self.png, "PNG", exif=b"II*\x00")
        self.query_error(self.png, "invalid_image")

    def test_cli_empty_and_errors(self) -> None:
        self.query_error(self.png, "invalid_gallery")
        self.build([])
        result = cli("query", "--gallery", self.gallery, "--image", self.png)
        self.assertEqual(result, {"schema_version": 1, "gallery_id": "test", "candidates": []})
        self.query_error(self.png, "invalid_limit", "--limit", "0")
        self.query_error(self.png, "invalid_arguments", "--limit", "bad")
        self.jpeg.write_bytes(b"private-photo")
        self.query_error(self.jpeg, "invalid_image")
        self.jpeg.unlink()
        self.query_error(self.jpeg, "invalid_image")
        path = self.gallery / "manifest.json"
        doc = json.loads(path.read_bytes())
        doc["dimension"] = 100
        path.write_text(json.dumps(doc))
        self.query_error(self.png, "incompatible_gallery")
