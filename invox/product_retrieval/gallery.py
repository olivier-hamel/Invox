"""Build immutable snapshots and publish them via a single manifest replacement."""

import hashlib
import json
import re
import shutil
from pathlib import Path
from uuid import uuid4

from .dinov2 import DIMENSION, PREPROCESSING, Dinov2Encoder
from .faiss_index import FlatIndex
from .manifest import Manifest, parse_manifest
from .service import Encoder, RetrievalError, Retriever
from .weights import CHECKPOINT

MANIFEST = "manifest.json"
INDEX = "index.faiss"
FORMAT = {
    "format_version": 1,
    "checkpoint": CHECKPOINT,
    "preprocessing_version": PREPROCESSING,
    "dimension": DIMENSION,
    "index_type": "IndexFlatIP",
}


def _read_checked(path: Path, digest: object) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RetrievalError("invalid_gallery", "Gallery file checksum mismatch.")
    return data


def _validate_snapshot(root: Path, data: bytes) -> Retriever:
    manifest = parse_manifest(data, root)
    doc = manifest.document
    if any(type(doc.get(k)) is not type(v) or doc[k] != v for k, v in FORMAT.items()):
        raise RetrievalError(
            "incompatible_gallery", "Rebuild with the current model and format."
        )
    name = doc.get("snapshot")
    if not isinstance(name, str) or not re.fullmatch(r"snapshot-[a-f0-9]{32}", name):
        raise ValueError("Invalid snapshot name")
    snapshot = root / name
    # The immutable copy binds the published row order and IDs to this build.
    if (snapshot / MANIFEST).read_bytes() != data:
        raise RetrievalError("invalid_gallery", "Published and archived manifests disagree.")
    for i, ref in enumerate(manifest.references):
        if ref.path != snapshot / f"{i}.image":
            raise ValueError("Invalid photo mapping")
        _read_checked(ref.path, doc["references"][i].get("sha256"))
    index_data = _read_checked(snapshot / INDEX, doc.get("index_sha256"))
    index = FlatIndex.load(index_data, DIMENSION, len(manifest.references))
    return Retriever(manifest.gallery_id, manifest.references, Dinov2Encoder(), index)


def load_gallery(gallery: Path) -> Retriever:
    """Open one validated version of a trusted local gallery."""
    try:
        root = gallery.resolve()
        return _validate_snapshot(root, (root / MANIFEST).read_bytes())
    except (OSError, ValueError, RecursionError) as exc:
        raise RetrievalError(
            "invalid_gallery", "Cannot read gallery manifest, index or photos."
        ) from exc


def _write_snapshot(snapshot: Path, catalog: Manifest, encoder: Encoder) -> bytes:
    index = FlatIndex(DIMENSION)
    rows = []
    for i, ref in enumerate(catalog.references):
        try:
            photo = ref.path.read_bytes()
        except OSError as exc:
            raise RetrievalError(
                "missing_reference", f"Cannot read reference at row {i}."
            ) from exc
        index.add(encoder.encode(photo))
        target = snapshot / f"{i}.image"
        target.write_bytes(photo)
        rows.append(
            {
                "product_id": ref.product_id,
                "reference_id": ref.reference_id,
                "path": str(target.relative_to(snapshot.parent)),
                "sha256": hashlib.sha256(photo).hexdigest(),
            }
        )
    raw_index = index.dump()
    (snapshot / INDEX).write_bytes(raw_index)
    document = {
        **FORMAT,
        "gallery_id": catalog.gallery_id,
        "snapshot": snapshot.name,
        "index_sha256": hashlib.sha256(raw_index).hexdigest(),
        "references": rows,
    }
    data = json.dumps(document, indent=2).encode("utf-8")
    (snapshot / MANIFEST).write_bytes(data)
    return data


def build_gallery(manifest: Path, output: Path) -> str:
    """Return the gallery ID after publishing a fully validated snapshot."""
    try:
        catalog = parse_manifest(manifest.read_bytes(), manifest.parent)
    except (OSError, ValueError, RecursionError) as exc:
        raise RetrievalError(
            "invalid_manifest", "Check catalog file, IDs and reference paths."
        ) from exc

    snapshot = output / f"snapshot-{uuid4().hex}"
    try:
        snapshot.mkdir(parents=True)
        try:
            data = _write_snapshot(snapshot, catalog, Dinov2Encoder())
            pending = snapshot / "pending.json"
            pending.write_bytes(data)
            _validate_snapshot(output, pending.read_bytes())
            pending.replace(output / MANIFEST)
        except Exception:
            shutil.rmtree(snapshot)
            raise
    except (OSError, ValueError) as exc:
        raise RetrievalError("build_failed", "Cannot write or validate the gallery.") from exc
    return catalog.gallery_id
