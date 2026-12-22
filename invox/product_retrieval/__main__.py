"""File and JSON boundary for python -m invox.product_retrieval."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Never

from . import RetrievalError, build_gallery, load_gallery
from .service import DEFAULT_LIMIT, SCHEMA_VERSION


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        raise RetrievalError("invalid_arguments", message)


def _run() -> dict[str, object]:
    parser = _Parser(prog="python -m invox.product_retrieval")
    commands = parser.add_subparsers(required=True, dest="command")
    build = commands.add_parser("build-gallery")
    build.add_argument("--manifest", required=True, type=Path)
    build.add_argument("--output", required=True, type=Path)
    query = commands.add_parser("query")
    query.add_argument("--gallery", required=True, type=Path)
    query.add_argument("--image", required=True, type=Path)
    query.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    args = parser.parse_args()
    if args.command == "build-gallery":
        gallery_id = build_gallery(args.manifest, args.output)
        return {"schema_version": SCHEMA_VERSION, "gallery_id": gallery_id}

    retriever = load_gallery(args.gallery)
    try:
        image = args.image.read_bytes()
    except OSError as exc:
        raise RetrievalError("invalid_image", "Cannot read query image.") from exc
    return asdict(retriever.retrieve(image, limit=args.limit))


def main() -> int:
    try:
        print(json.dumps(_run(), allow_nan=False))
    except RetrievalError as exc:
        error = {"code": exc.code, "message": str(exc)}
        print(json.dumps({"schema_version": SCHEMA_VERSION, "error": error}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
