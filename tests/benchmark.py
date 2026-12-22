"""Manual smoke benchmark with public-domain Met collection photographs."""

import hashlib
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.request import urlopen

from invox.product_retrieval import load_gallery

from .cli import cli

ORIGINALS = "https://images.metmuseum.org/CRDImages/ci/original/"
TIMEOUT_SECONDS = 60
WARM_REPEATS = 5
# Object ID, original photograph, SHA-256. Only front views enter the catalog.
FRONTS = {
    "91908": (
        "C.I.60.22.6_F",
        "202cf413288b402e2aeaba3f9fd653ee34424ebb5290b410532a70d74bd607fd",
    ),
    "84364": (
        "C.I.38.23.39_F",
        "d0b5eae5043108db302bd7b99f1c7f0038e081f3b5160934009d7af74912658e",
    ),
    "92005": (
        "C.I.42.35_F",
        "81fe959863cb5f046fdba9128241f004a9416837f5cb2108f8f0ce11b920f910",
    ),
    "91375": (
        "C.I.46.95.49_F",
        "c478fd3c0356400af9bc7500b7dbe4dd0fb6d7cd9791a4f2478a030d32583028",
    ),
}
QUERIES = {
    "91908": (
        "C.I.60.22.6_B",
        "07610eac03606a3fed4e76fbcf891210058be7fbbc7d3933f5c2dc04e789ac83",
    ),
    "83934": ("1984.83_F", "a9e0f6d61ea9ebdc60a2603be126f06f04522a52374b8c4aa3881fb61b21bf0d"),
}


def download(root: Path, name: str, digest: str) -> Path:
    path = root / f"{name}.jpg"
    with urlopen(ORIGINALS + path.name, timeout=TIMEOUT_SECONDS) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Check source photograph {name}")
    path.write_bytes(data)
    return path


def benchmark(root: Path) -> None:
    gallery = root / "gallery"
    catalog = root / "catalog.json"
    references = [
        {"product_id": product, "reference_id": name, "path": download(root, name, digest).name}
        for product, (name, digest) in FRONTS.items()
    ]
    catalog.write_text(json.dumps({"gallery_id": "met-v1", "references": references}))
    cli("build-gallery", "--manifest", catalog, "--output", gallery)
    manifest = json.loads((gallery / "manifest.json").read_bytes())
    paths = {r["reference_id"]: gallery / r["path"] for r in manifest["references"]}
    size = sum(f.stat().st_size for f in gallery.rglob("*") if f.is_file())
    print(f"{len(FRONTS)} products, {len(paths)} vectors, {size} gallery bytes")

    loaded = load_gallery(gallery)
    for product, fixture in QUERIES.items():
        photo = download(root, *fixture)
        start = perf_counter()
        result = cli("query", "--gallery", gallery, "--image", photo, "--limit", "2")
        elapsed = perf_counter() - start
        print(f"{product} ({elapsed:.3f} s): {result}")
        products = [hit["product_id"] for hit in result["candidates"]]
        assert len(products) == len(set(products)) == 2
        for hit in result["candidates"]:
            ref = hit["reference_id"]
            assert ref == FRONTS[hit["product_id"]][0]
            assert paths[ref].read_bytes() == (root / f"{ref}.jpg").read_bytes()
        assert (product in products) == (product in FRONTS)

        data = photo.read_bytes()
        loaded.retrieve(data, limit=2)
        timings = []
        for _ in range(WARM_REPEATS):
            start = perf_counter()
            warm = loaded.retrieve(data, limit=2)
            timings.append(perf_counter() - start)
            assert [c.product_id for c in warm.candidates] == products
        print(f"{product} warm median ({WARM_REPEATS} runs): {median(timings):.3f} s")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        benchmark(Path(directory))
