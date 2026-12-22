# Python CPU checks

These rules cover `invox/`, `tests/`, `requirements.txt`, `pyproject.toml` and
`.github/workflows/python.yml`. Support CPython 3.12 on Ubuntu 24.04 x86-64
with AVX2, venv, pip 24 or newer, CA certificates, libgomp1, 4 GiB free disk,
4 GiB RAM and a writable local filesystem. Use Bash from the repository root.
Setup needs HTTPS to PyPI, its file host and download.pytorch.org. No GPU,
system Python packages, credentials or database are required.

## Setup and automated gates

Start from a fresh checkout. Use the same steps in the GitHub Actions
`python-cpu` job on every pull request to main and push to main. Run locally
for each change to the covered paths. Record revision, interpreter, commands,
exit statuses and CI link or pending job in the PR or handoff. All commands
must succeed and both test suites must run with no skips.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install --only-binary=:all: --require-hashes -r requirements.txt
python -m pip check
python -m ruff format --check .
python -m ruff check .
python -m mypy invox tests
python -m compileall -q invox tests
python -m unittest discover -s tests/unit -v
```

Finish with the [retrieval integration gate](retrieval.md#automated-gate)
in the same shell. The package runs directly from the checkout. There is no
wheel distribution or native source build to test. Compile and exercise the
module with `python -m`. No minimum line percentage replaces contract tests.

Keep tests under `tests/unit/` and `tests/integration/` as `test_*.py`
using standard-library unittest, temporary directories and synthetic inputs.
Test public Python and subprocess entry points, return types, invalid inputs,
exit codes, JSON and failure isolation. Run the offline suite before fetching
weights. Check typing at external boundaries, keep exemptions local to
untyped dependencies and limit McCabe complexity to 10 per function with Ruff.

## Reproduction and changes

Re-activate the venv and run `python -m unittest discover -s tests/unit -v -f`
to stop at the first failure. Check the failing assertion, captured command,
stdout and stderr with synthetic inputs. Check `python -m pip list` against
the pins if imports fail. For wheel errors check architecture, Python minor
version and network access. Retry from a fresh venv, keeping hash checks on.

Maintain exact versions and SHA-256 hashes by hand for all direct and
transitive wheels in requirements.txt, including Ruff 0.14.14 and mypy 1.19.1.
Check hashes against the publisher's wheel listing. For runtime, workflow,
tool or dependency upgrades, review the changed pins, rerun both suites and
the [manual benchmark](retrieval.md#manual-benchmark) from a fresh checkout.
Review the Actions job log on the PR for the same commands and passing results.
Record any blocked check with its cause. A hosted run requires a pushed revision.
