"""Candidate retrieval. Use load_gallery once, then Retriever.retrieve per photo."""

from .gallery import build_gallery, load_gallery
from .service import Candidate, RetrievalError, RetrievalResult, Retriever

__all__ = [
    "Candidate",
    "RetrievalError",
    "RetrievalResult",
    "Retriever",
    "build_gallery",
    "load_gallery",
]
