"""Exercise the public module in a new process, including JSON and status."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def cli(*args: str | Path, status: int = 0) -> dict[str, Any]:
    run = subprocess.run(
        [sys.executable, "-m", "invox.product_retrieval", *args],
        capture_output=True,
        text=True,
    )
    if "private-photo" in run.stderr or "private-photo" in run.stdout:
        raise AssertionError("CLI exposed test photo data")
    if run.returncode != status or "Traceback" in run.stderr:
        raise AssertionError(f"{args} exited {run.returncode}: {run.stdout} {run.stderr}")
    result = json.loads(run.stdout)
    if not isinstance(result, dict) or result.get("schema_version") != 1:
        raise AssertionError(f"Unexpected CLI output: {result}")
    return result
