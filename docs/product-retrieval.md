# Stage 1 garment retrieval

## Build and query

From the repository root, complete the [Python CPU setup](engineering/python.md#setup-and-automated-gates)
and [model setup](engineering/retrieval.md#automated-gate) once. Stay in the
activated venv. On a new shell, run `source .venv/bin/activate` and repeat
the exports. The default model directory is `.cache/dinov2-small`. The only
model download is the explicit `fetch_weights` command.

Supply a UTF-8 `catalog.json` like this, using your own reference files.

```json
{
  "gallery_id": "pilot-v1",
  "references": [
    {"product_id": "p-103", "reference_id": "p-103-front", "path": "front.jpg"},
    {"product_id": "p-103", "reference_id": "p-103-back", "path": "back.jpg"},
    {"product_id": "p-208", "reference_id": "p-208-front", "path": "other.png"}
  ]
}
```

IDs and paths must be nonblank strings. A reference ID is unique across
the gallery. Reuse a product ID for multiple views. Give changed catalogs
new gallery IDs so a saved result identifies its original reference set.
The builder reads relative paths from the catalog's directory and accepts
absolute paths. Use a trusted catalog and a dedicated local output directory.
A deliberate empty catalog has `"references": []`.

Use still JPEG or PNG photos. The shared decoder applies EXIF orientation
and converts to RGB. It rejects photos over 40 million pixels, including
extreme aspect ratios that would exceed that limit during resizing.

```bash
python -m invox.product_retrieval build-gallery --manifest catalog.json --output gallery/
python -m invox.product_retrieval query --gallery gallery/ --image garment.jpg --limit 20
```

Each command writes one JSON document to stdout and exits 0 on success.
The build returns `{"schema_version": 1, "gallery_id": "pilot-v1"}`.
A query returns a document like this.

```json
{
  "schema_version": 1,
  "gallery_id": "pilot-v1",
  "candidates": [
    {"product_id": "p-103", "reference_id": "p-103-front", "similarity": 0.8124},
    {"product_id": "p-208", "reference_id": "p-208-front", "similarity": 0.7791}
  ]
}
```

The limit is a positive integer, default 20. Each product gets its highest
cosine score. For an exact score tie within one product, the lexicographically
smallest reference ID wins. Order products by descending score, then ascending
product ID using Python string order. Ranking uses unrounded scores. With
fewer products than requested, all products appear. An empty gallery returns
`"candidates": []` after validating and encoding the query.

The score measures visual resemblance. An absent garment can yield high
scores. Pass the intake photo, result and access to the matching gallery
to the later verifier. Exact identity, external candidate sources and
fallback descriptions belong to later stages.

### Failures

A failed command exits 1 with one JSON error, for example
`{"schema_version":1,"error":{"code":"invalid_image","message":"Cannot read query image."}}`.
Python raises `RetrievalError` with the same `code` and a readable message.

| Code | What to check |
| --- | --- |
| `invalid_arguments`, `invalid_limit` | Check flags and supply a positive integer. |
| `invalid_manifest`, `missing_reference` | Check the input JSON, unique IDs, paths and permissions. Rows are zero-based. |
| `invalid_image` | Check the file, format and size of the intake or reference photo. |
| `model_unavailable`, `invalid_embedding` | Verify the CPU environment and reinstall the pinned weights. |
| `build_failed` | Check output permissions, disk space and local rename support. |
| `invalid_gallery`, `incompatible_gallery` | Check readability and rebuild from originals using the current environment. |

## Python API

Load the gallery once. The first valid image loads the model for reuse.
The CLI calls the same method. Use `dataclasses.asdict` to serialize a result.

```python
from dataclasses import asdict
import json
from pathlib import Path

from invox.product_retrieval import load_gallery

retriever = load_gallery(Path("gallery"))
photo = Path("garment.jpg").read_bytes()
result = retriever.retrieve(photo, limit=20)
print(json.dumps(asdict(result)))
for candidate in result.candidates:
    original = retriever.reference_path(candidate.reference_id).read_bytes()
```

`build_gallery(Path("catalog.json"), Path("gallery"))` returns the published
gallery ID. `retrieve(image_bytes, *, limit=20)` returns a `RetrievalResult`
with an ordered tuple of `Candidate` objects. `reference_path` returns a
snapshot-specific path and raises `KeyError` for an unknown reference.

For a JSON-only consumer, read `gallery/manifest.json` once, check the
gallery ID against the result and find the row with both matching IDs in
`references`. Join its `path` to the gallery root to read the original bytes.
The `.image` files contain the original JPEG or PNG, including metadata.
Use the archived `gallery/snapshot-*/manifest.json` for an older result.
All paths are relative to the gallery root even in archived copies.
Protect these directories like the source photos. The query photo stays
in memory and is never copied to the gallery.

## Module map

| Owner | Entry point and responsibility |
| --- | --- |
| [Public package](../invox/product_retrieval/__init__.py) | Builder, loader, retriever, typed results and errors |
| [Service](../invox/product_retrieval/service.py) | `Retriever.retrieve`, ranking and the `Encoder` and `Search` protocols |
| [DINOv2](../invox/product_retrieval/dinov2.py) | Shared preprocessing and normalized float32 class token |
| [Weights](../invox/product_retrieval/weights.py) | Checkpoint identity and checksum verification for [setup](../invox/product_retrieval/fetch_weights.py) and inference |
| [FAISS](../invox/product_retrieval/faiss_index.py) | Exact index, validation, serialization and search |
| [Gallery](../invox/product_retrieval/gallery.py) | Build, publish and load snapshots using the [manifest reader](../invox/product_retrieval/manifest.py) |
| [CLI](../invox/product_retrieval/__main__.py) | File arguments, JSON and process status |

### Decisions and recovery

- Use the [pinned CPU baseline](engineering/retrieval.md#baseline) for a
  reproducible first measurement. The service receives float arrays and
  row/score pairs. The exact index returns every row so many views or a tie
  at the cutoff cannot hide a product. Memory for hits and search work grow
  with reference count. The benchmark covers a small catalog only.
- Gallery format 1 stores the checkpoint, preprocessing version, dimension,
  index type, snapshot name, index checksum and an ordered row mapping with
  photo checksums. Loading checks the published and archived manifests, every
  photo and the index bytes before native parsing. It checks index type,
  metric, dimension, count and unit norms. Load only trusted builder output.
  Checksums detect corruption but cannot authenticate who created a gallery.
- Each build writes a new snapshot and validates it through the loader's
  checks. One same-filesystem rename replaces the root manifest. Overlapping
  successful writers publish in rename order. Existing readers keep their
  version. An interrupted build can leave an unreferenced directory. Retry
  with the same output. Keep old snapshots while readers or saved results
  depend on them. Reclaim unused ones only when no builds are in progress.
  To roll back, use the prior environment and atomically replace the root
  manifest with a copy of the previous snapshot's manifest. This assumes
  local filesystem rename semantics and provides no power-loss guarantee.
