"""Shared input checks for the source catalog and published row mapping."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .service import Reference


@dataclass(frozen=True)
class Manifest:
    gallery_id: str
    references: list[Reference]
    document: dict[str, Any]


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("Expected a nonempty string")
    value.encode("utf-8")
    return value


def parse_manifest(data: bytes, root: Path) -> Manifest:
    document = json.loads(data.decode("utf-8"))
    if not isinstance(document, dict) or not isinstance(document.get("references"), list):
        raise ValueError("Expected a references list")
    gallery_id = _text(document.get("gallery_id"))
    references = []
    seen = set()
    for row in document["references"]:
        if not isinstance(row, dict):
            raise ValueError("Expected a reference object")
        reference_id = _text(row.get("reference_id"))
        if reference_id in seen:
            raise ValueError("Duplicate reference ID")
        seen.add(reference_id)
        references.append(
            Reference(_text(row.get("product_id")), reference_id, root / _text(row.get("path")))
        )
    return Manifest(gallery_id, references, document)
