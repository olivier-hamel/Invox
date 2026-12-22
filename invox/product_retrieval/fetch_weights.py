"""Explicit network setup for the local DINOv2 adapter."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from .service import RetrievalError
from .weights import CHECKPOINT, SHA256, model_directory, verify

DOWNLOAD_TIMEOUT_SECONDS = 120


def fetch() -> None:
    repository, revision = CHECKPOINT.split("@")
    directory = model_directory()
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as pending:
        for name, digest in SHA256.items():
            url = f"https://huggingface.co/{repository}/resolve/{revision}/{name}"
            path = Path(pending) / name
            with (
                urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response,
                path.open("wb") as out,
            ):
                shutil.copyfileobj(response, out)
            verify(path, digest)
            path.replace(directory / name)


if __name__ == "__main__":
    try:
        fetch()
    except (OSError, RetrievalError) as exc:
        raise SystemExit(f"Cannot install {CHECKPOINT}: {exc}") from exc
