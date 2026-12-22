# Stage 1 handoff

The [public contract](product-retrieval.md) takes one intake photo and a
loaded gallery. Preserve the intake bytes and `gallery_id` alongside the
ranked result. The verifier can open each winning original by reference ID.
No external matching service is called.

## Adoption review

Before scaffolding, the independent read-only reviewer `qa_review` checked
both stack documents and their links against the [QA guide](engineering/quality-assurance.md).
The reviewer requested three revisions.

| Finding | Resolution |
| --- | --- |
| CLI outcomes, especially the empty gallery, needed explicit checks. | Require success and error schemas, statuses, unreadable galleries and invalid images even with no references. |
| Native index parsing and photo integrity needed a trust boundary. | Restrict inputs to trusted builds, verify bytes before FAISS parsing and exercise swapped, truncated and altered files. |
| Temporary photos made the manual check hard to review. | Identify the absent garment, link the museum records and require more products than shortlist slots. |

The same reviewer rechecked the changes and cleared scaffolding. Commit
`3eba275` contains only the reviewed rules and guide links. The CPU pins
follow in `cd6e169`. No older gallery format existed to migrate. Tests use
deliberate incompatibilities to verify rejection.

## Local verification

Used a separate clean Git worktree on Ubuntu 24.04.5 x86-64 with CPython
3.12.3 and pip 24.0. Created a fresh venv at the dependency commit, checked
all 32 wheel hashes against the publishers and kept the same pins for the
implementation checkout. Run the [Python checks](engineering/python.md#setup-and-automated-gates)
then the [retrieval checks](engineering/retrieval.md#automated-gate) from the root.

The first clean run at `799067e` passed 16 unit and four integration tests.
Two additional CLI cases exposed tracebacks. A symlink loop during
gallery resolution now returns `invalid_gallery` (`b2cfcbe`). During final
review, `qa_review` identified a truncated EXIF header in a valid PNG
container. Reproduced with Pillow and `exif=b"II*\x00"`. The decoder now
translates that failure to `invalid_image` (`74c639d`). Both regressions have
subprocess coverage. Error tests check both streams for leaked fixture data.

All of the following passed at `74c639d` with zero exit status and no skips.

| Command | Outcome |
| --- | --- |
| `python -m pip install --only-binary=:all: --require-hashes -r requirements.txt` and `python -m pip check` | Pinned environment consistent |
| `python -m ruff format --check .` and `python -m ruff check .` | Formatting and lint clean |
| `python -m mypy invox tests` and `python -m compileall -q invox tests` | 19 files type-checked, compilation succeeded |
| `python -m unittest discover -s tests/unit -v` | 16 passed, including 20 views of one product, ties, corruption, interrupted publication and concurrent readers |
| `python -m invox.product_retrieval.fetch_weights` | Configuration and safetensors matched pinned SHA-256 values |
| `python -m unittest discover -s tests/integration -v` | Six passed with real CPU DINOv2, FAISS and subprocess checks |

The CLI and Python examples in [the module guide](product-retrieval.md)
were also run on a temporary two-product catalog with three references.
Both paths returned identical scores, order and reference IDs. The original
photo bytes resolved through the Python API.

## Real-photo check

Ran `python -m tests.benchmark` using the [manual procedure](engineering/retrieval.md#manual-benchmark).
The [benchmark](../tests/benchmark.py) pins six public-domain Met photographs
by SHA-256. Inspected the front and back photos of object 91908 and compared
the similar dark frock coats. The gallery contained front views of 91908,
84364, 92005 and 91375. The back of 91908 and the striped coat 83934 were
reserved for queries.

The CPU was an Intel Core i7-8650U at 1.90 GHz with four physical cores and
eight logical CPUs. Used `OMP_NUM_THREADS=2` and `OPENBLAS_NUM_THREADS=1`.
The four products occupied four 384-dimensional rows. The gallery totaled
1,342,743 bytes including photos, index and both manifest copies.
Each CLI time includes process startup, validation, model load, query and
JSON parsing. Each warm time is the median of five Python calls on
in-memory bytes after a warm-up with the same loaded gallery.

The run at `74c639d` exited 0. Scores below are rounded to four decimals.

| Intake | First candidate | Second candidate | CLI | Warm median |
| --- | --- | --- | --- | --- |
| 91908 back | 84364 (0.6644) | 91908 (0.5601) | 7.576 s | 0.339 s |
| 83934 front, absent | 91375 (0.8415) | 84364 (0.7375) | 7.983 s | 0.221 s |

The known product reached the two-product shortlist at rank two behind a
lookalike. The winning reference for 91908 was `C.I.60.22.6_F`. Every returned
photo matched the corresponding original byte for byte. The highest score
occurred on the absent query. Neither its score nor its rank establishes
identity. These two queries give an initial CPU baseline. They cannot
estimate recall on intake photos or latency at catalog scale.

## Merge status

The independent reviewer rechecked the full adoption diff through
`74c639d`, the staged guides and this handoff against the clean-checkout
log. The EXIF fix and regression resolved the final finding. The reviewer
cleared local adoption with no further findings.

Reviewed the changed code, callers, tests, instructions, links and staged
files. Checked `git branch --show-current`, `git log --format=%s origin/main..HEAD`,
`git diff --check`, `git diff --cached --check` and
`git diff --check origin/main...HEAD` after fetching origin.
The [python-cpu workflow](../.github/workflows/python.yml) matches the 14
documented shell steps. Hosted CI and pull request approval remain pending.
The local run does not satisfy those merge gates.
