"""The only supported checkpoint. Model loading never contacts the network."""

import hashlib
import os
from pathlib import Path

from .service import RetrievalError

CHECKPOINT = "facebook/dinov2-small@ed25f3a31f01632728cabb09d1542f84ab7b0056"
SHA256 = {
    "config.json": "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d",
    "model.safetensors": "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1",
}


def model_directory() -> Path:
    return Path(os.environ.get("INVOX_MODEL_DIR", ".cache/dinov2-small"))


def verify(path: Path, expected: str) -> None:
    try:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() == expected:
                return
    except OSError as exc:
        raise RetrievalError(
            "model_unavailable", "Cannot read model. Run fetch_weights."
        ) from exc
    raise RetrievalError("model_unavailable", "Model checksum mismatch. Run fetch_weights.")
