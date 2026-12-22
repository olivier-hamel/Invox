# DINOv2 and FAISS CPU checks

Apply to `invox/product_retrieval/`, its tests and benchmark under `tests/`,
model and gallery format changes and all [Python stack](python.md) pins.
Use the [clean CPU setup](python.md#setup-and-automated-gates) and run from
the repository root in that environment. Fetching the model needs HTTPS to
huggingface.co and its file CDN. The manual fixture needs images.metmuseum.org
and its CDN. Neither requires accounts. Inference runs locally and offline.

## Baseline

Use CPU Torch 2.8.0+cpu, Transformers 4.57.6, safetensors 0.7.0, Pillow
12.2.0, NumPy 2.3.5 and faiss-cpu 1.13.2. Pin
[facebook/dinov2-small](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056)
at `ed25f3a31f01632728cabb09d1542f84ab7b0056`. Verify SHA-256 for
`model.safetensors` (`ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`)
and `config.json` (`1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`)
before use. No remote code or pickle fallback.

The [Small model](https://github.com/facebookresearch/dinov2/blob/main/MODEL_CARD.md)
provides a 384-dimensional class token. Version the shared preprocessing
(EXIF transpose, RGB, bicubic short edge 256, center crop 224 and ImageNet
normalization). Use eval mode, CPU inference and unit float32 vectors.
[Exact inner product](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)
on unit vectors gives cosine similarity. There is no training, approximate
index tuning, GPU support or identity threshold to validate in this stage.

## Automated gate

After the Python checks, run the following locally and in the same
`python-cpu` job on every PR to main and push to main. Record results and
revision in the handoff or PR. Require zero exits and no skipped tests.

```bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
export INVOX_MODEL_DIR="$PWD/.cache/dinov2-small"
python -m invox.product_retrieval.fetch_weights
python -m unittest discover -s tests/integration -v
```

- Offline units use deterministic encoders and controlled hits. Exercise
  best view, tied views and products independent of row order, duplicate-heavy
  shortlists, default and explicit limits, empty results and schema v1 errors.
- Run real Pillow and FAISS offline. Check malformed, unsupported and oversized
  photos, orientation, finite unit vectors, exact scores, row mappings and
  original photo resolution. Reject missing references, duplicate IDs, malformed
  or incompatible metadata, corrupt or mismatched indexes, dimensions, counts,
  metric and reordered rows. Test a truncated or swapped index and changed
  photo bytes. Accept only locally trusted builder outputs. Verify integrity
  before native FAISS deserialization. Checksums detect accidental damage
  and provide no authentication. Interrupt publication, retry and overlap
  readers with rebuilds. A reader must see one complete snapshot.
- Integration must exercise the real pinned encoder and index together,
  JPEG and PNG, repeatability within float tolerance, build and query through
  the CLI, and a missing or corrupt model. Assert the complete success JSON
  shape including a valid empty gallery and invalid image bytes even against
  an empty gallery. Test unreadable and incompatible galleries via CLI. Verify
  single-document stdout, structured errors with nonzero status and absence
  of photo data in diagnostics.
- For any model, preprocessing, library or format upgrade run both gates,
  check a previous gallery with the new loader and compare the benchmark.
  Bump compatibility metadata when vectors or storage change. Reject incompatible
  versions, rebuild from originals and retain the previous snapshot and
  environment for rollback. For initial adoption simulate mismatches since no
  older galleries exist.

## Manual benchmark

For adoption and changes affecting inference, storage, ranking, CLI or pins,
run `python -m tests.benchmark` after the automated gate. Use the script's
hash-pinned public Met collection photographs in temporary storage. Use the
collection links to inspect the front and back of [frock coat 91908](https://www.metmuseum.org/art/collection/search/91908)
against [similar coat 84364](https://www.metmuseum.org/art/collection/search/84364)
and [held-out coat 83934](https://www.metmuseum.org/art/collection/search/83934).
Confirm the query is a different photograph. Include at least three gallery
products so a top-two result can miss the target. The script
must build via CLI, run fresh CLI queries at limit two for the back view and
absent garment and resolve the returned references byte for byte. Expect
distinct candidates, the known coat in the shortlist, and only gallery
products for the absent garment. Scores express resemblance only.

Record command, inputs, ranks or misses, hardware, thread settings, number of
products and vectors, bytes and wall time per query including startup in the
PR or handoff. Establish the initial baseline here and investigate regressions
on comparable hardware before merging. Keep real photos, weights, paths to
private data and galleries out of Git.

## Reproduction

Repeat the export and fetch commands in a fresh checkout. For a checksum or
network failure verify the pinned revision, CDN access, free disk and cache
permissions. Retry with an empty INVOX_MODEL_DIR directory. Never bypass
verification. For a failing test rerun the relevant discovery command with
`-f`. For ranking drift repeat the benchmark on the same CPU with the stated
thread counts and compare model and preprocessing metadata, gallery rows
and scores. For publication errors check local rename support and free
space, then retry the build in a new output directory. Preserve the failed
revision and sanitized error code for review.
