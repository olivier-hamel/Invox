import unittest
from array import array
from io import BytesIO
from unittest.mock import patch

import faiss
from PIL import Image

from invox.product_retrieval import RetrievalError
from invox.product_retrieval.dinov2 import Dinov2Encoder, _crop
from invox.product_retrieval.faiss_index import FlatIndex


class PhotoTests(unittest.TestCase):
    def test_exif_orientation_precedes_cropping(self) -> None:
        image = Image.new("RGB", (320, 256), "navy")
        image.paste("orange", (0, 0, 160, 256))
        exif = Image.Exif()
        exif[274] = 6  # A quarter turn clockwise
        photo = BytesIO()
        image.save(photo, "PNG", exif=exif)
        oriented = _crop(photo.getvalue())
        self.assertEqual(oriented.size, (224, 224))
        self.assertEqual(oriented.mode, "RGB")
        self.assertEqual(
            oriented.tobytes(),
            image.transpose(Image.Transpose.ROTATE_270).crop((16, 48, 240, 272)).tobytes(),
        )

    def test_invalid_and_unsupported_inputs_need_no_weights(self) -> None:
        stream = BytesIO()
        Image.new("L", (4, 4)).save(stream, "GIF")
        for data in (b"", b"broken", stream.getvalue(), b"\x89PNG\r\n\x1a\n"):
            with self.subTest(data=data), self.assertRaises(RetrievalError) as error:
                Dinov2Encoder().encode(data)
            self.assertEqual(error.exception.code, "invalid_image")

    def test_pixel_limit_checked_before_decode(self) -> None:
        stream = BytesIO()
        Image.new("RGB", (10, 10)).save(stream, "JPEG")
        with (
            patch("invox.product_retrieval.dinov2.MAX_PIXELS", 99),
            self.assertRaises(RetrievalError),
        ):
            Dinov2Encoder().encode(stream.getvalue())


class FaissTests(unittest.TestCase):
    def test_reject_wrong_metric_dimension_and_count(self) -> None:
        wrong_metric = bytes(faiss.serialize_index(faiss.IndexFlatL2(2)))
        empty = FlatIndex(2).dump()
        for data, dim, count in ((wrong_metric, 2, 0), (empty, 3, 0), (empty, 2, 1)):
            with self.subTest(dim=dim, count=count), self.assertRaises(RetrievalError):
                FlatIndex.load(data, dim, count)

    def test_reject_non_unit_and_nonfinite_vectors(self) -> None:
        index = FlatIndex(2)
        index.add(array("f", [1, 0]))
        for bad in ([0, 0], [1, 1], [float("nan"), 0], [float("inf"), 0], [1]):
            with self.subTest(bad=bad):
                with self.assertRaises(RetrievalError):
                    index.add(array("f", bad))
                with self.assertRaises(RetrievalError):
                    list(index.search(array("f", bad)))
