"""Rank visually similar products without deciding identity."""

from array import array
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

SCHEMA_VERSION = 1
DEFAULT_LIMIT = 20


class RetrievalError(Exception):
    """An expected failure with a safe message for the CLI."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class Encoder(Protocol):
    def encode(self, image_bytes: bytes) -> array[float]:
        """Return a unit float32 vector or raise RetrievalError."""
        ...


class Search(Protocol):
    def search(self, vector: array[float]) -> Iterable[tuple[int, float]]:
        """Yield each reference row and its cosine similarity, in any order."""
        ...


@dataclass(frozen=True)
class Reference:
    product_id: str
    reference_id: str
    path: Path


@dataclass(frozen=True)
class Candidate:
    product_id: str
    reference_id: str
    similarity: float


@dataclass(frozen=True)
class RetrievalResult:
    gallery_id: str
    candidates: tuple[Candidate, ...]
    schema_version: int = SCHEMA_VERSION


def _rank(candidate: Candidate) -> tuple[float, str, str]:
    return (-candidate.similarity, candidate.product_id, candidate.reference_id)


class Retriever:
    def __init__(
        self,
        gallery_id: str,
        references: Sequence[Reference],
        encoder: Encoder,
        index: Search,
    ) -> None:
        self.gallery_id = gallery_id
        self._references = tuple(references)
        self._paths = {ref.reference_id: ref.path for ref in references}
        self._encoder = encoder
        self._index = index

    def reference_path(self, reference_id: str) -> Path:
        """Resolve an original in this snapshot, even after another publication."""
        return self._paths[reference_id]

    def retrieve(self, image_bytes: bytes, *, limit: int = DEFAULT_LIMIT) -> RetrievalResult:
        if type(limit) is not int or limit < 1:
            raise RetrievalError("invalid_limit", "Limit must be a positive integer.")
        vector = self._encoder.encode(image_bytes)
        best: dict[str, Candidate] = {}
        # A cutoff on rows could hide another product or split a tie.
        for row, score in self._index.search(vector):
            ref = self._references[row]
            hit = Candidate(ref.product_id, ref.reference_id, score)
            previous = best.get(hit.product_id)
            if previous is None or _rank(hit) < _rank(previous):
                best[hit.product_id] = hit
        return RetrievalResult(self.gallery_id, tuple(sorted(best.values(), key=_rank)[:limit]))
