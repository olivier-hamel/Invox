"""Exact cosine search over normalized rows in a CPU IndexFlatIP."""

from array import array
from collections.abc import Iterator

import faiss
import numpy as np
from numpy.typing import NDArray

from .service import RetrievalError

NORM_TOLERANCE = 1e-5


def _unit_rows(rows: NDArray[np.float32], dimension: int) -> bool:
    return rows.shape[1] == dimension and bool(
        np.allclose(np.linalg.norm(rows, axis=1), 1, rtol=0, atol=NORM_TOLERANCE)
    )


class FlatIndex:
    def __init__(self, dimension: int) -> None:
        self._index = faiss.IndexFlatIP(dimension)

    def _row(self, vector: array[float]) -> NDArray[np.float32]:
        row = np.asarray(vector, dtype=np.float32).reshape(1, -1)
        if not _unit_rows(row, self._index.d):
            raise RetrievalError(
                "invalid_embedding",
                "Expected a finite unit vector of the configured dimension.",
            )
        return row

    def add(self, vector: array[float]) -> None:
        self._index.add(self._row(vector))

    def dump(self) -> bytes:
        return bytes(faiss.serialize_index(self._index))

    @classmethod
    def load(cls, data: bytes, dimension: int, count: int) -> "FlatIndex":
        """Load only integrity-checked bytes from a trusted builder."""
        try:
            index = faiss.deserialize_index(np.frombuffer(data, dtype=np.uint8))
        except RuntimeError as exc:
            raise RetrievalError("invalid_gallery", "Cannot decode FAISS index.") from exc
        if (
            not isinstance(index, faiss.IndexFlatIP)
            or index.metric_type != faiss.METRIC_INNER_PRODUCT
            or index.d != dimension
            or index.ntotal != count
            or not _unit_rows(index.reconstruct_n(0, count), dimension)
        ):
            raise RetrievalError("invalid_gallery", "FAISS rows do not match the gallery.")
        loaded = cls(dimension)
        loaded._index = index
        return loaded

    def search(self, vector: array[float]) -> Iterator[tuple[int, float]]:
        if self._index.ntotal:
            scores, rows = self._index.search(self._row(vector), self._index.ntotal)
            for row, score in zip(rows[0], scores[0], strict=True):
                yield int(row), float(score)
