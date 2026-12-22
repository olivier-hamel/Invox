import json
import unittest
from array import array
from dataclasses import asdict
from pathlib import Path

from invox.product_retrieval import RetrievalError, Retriever
from invox.product_retrieval.faiss_index import FlatIndex
from invox.product_retrieval.service import Reference


class AxisEncoder:
    def encode(self, image_bytes: bytes) -> array[float]:
        if image_bytes != b"query":
            raise RetrievalError("invalid_image", "Expected test photo.")
        return array("f", [1, 0])


class UnorderedIndex:
    def search(self, vector: array[float]) -> list[tuple[int, float]]:
        return [(2, 0.5), (1, 0.25), (0, 0.5), (3, 0.5), (4, -0.125)]


class RankingTests(unittest.TestCase):
    def test_best_view_and_ties_do_not_depend_on_hit_order(self) -> None:
        refs = [
            Reference("z", "first", Path("z")),
            Reference("a", "a-weak", Path("weak")),
            Reference("a", "c-side", Path("side")),
            Reference("a", "b-front", Path("front")),
            Reference("b", "last", Path("last")),
        ]
        retriever = Retriever("pilot", refs, AxisEncoder(), UnorderedIndex())
        result = retriever.retrieve(b"query")
        self.assertEqual(
            json.loads(json.dumps(asdict(result))),
            {
                "schema_version": 1,
                "gallery_id": "pilot",
                "candidates": [
                    {"product_id": "a", "reference_id": "b-front", "similarity": 0.5},
                    {"product_id": "z", "reference_id": "first", "similarity": 0.5},
                    {"product_id": "b", "reference_id": "last", "similarity": -0.125},
                ],
            },
        )
        self.assertEqual(
            retriever.retrieve(b"query", limit=1).candidates, result.candidates[:1]
        )
        self.assertEqual(retriever.reference_path("b-front"), Path("front"))

    def test_flat_index_fills_distinct_products_before_applying_limit(self) -> None:
        index = FlatIndex(2)
        refs = []
        for i in range(20):
            index.add(array("f", [1, 0]))
            refs.append(Reference("p00", f"view-{i}", Path(str(i))))
        for i in range(21, 0, -1):
            index.add(array("f", [0.6, 0.8]))
            refs.append(Reference(f"p{i:02}", f"ref-{i}", Path(str(i))))
        retriever = Retriever("pilot", refs, AxisEncoder(), index)
        hits = retriever.retrieve(b"query").candidates
        self.assertEqual([c.product_id for c in hits], [f"p{i:02}" for i in range(20)])
        self.assertEqual(hits[0].reference_id, "view-0")
        self.assertAlmostEqual(hits[1].similarity, 0.6)
        self.assertEqual(len(retriever.retrieve(b"query", limit=100).candidates), 22)

    def test_empty_gallery_still_validates_image_and_limit(self) -> None:
        retriever = Retriever("empty", [], AxisEncoder(), FlatIndex(2))
        self.assertEqual(retriever.retrieve(b"query").candidates, ())
        with self.assertRaises(RetrievalError) as error:
            retriever.retrieve(b"corrupt")
        self.assertEqual(error.exception.code, "invalid_image")
        for limit in (0, -1, True):
            with self.subTest(limit=limit), self.assertRaises(RetrievalError) as error:
                retriever.retrieve(b"query", limit=limit)
            self.assertEqual(error.exception.code, "invalid_limit")
