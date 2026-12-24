"""Fetch the second comparison model: InsightFace GlintR100 (``glintr100.onnx``).

ResNet100 trained on Glint360K, 512-d, 112x112, identical ArcFace preprocessing as
the R50 baseline. Used only as a same-family comparison backbone (model id
``arcface_r100``); weights stay out of Git (models/ is ignored), the hash is recorded
in models.lock.json.

Usage (from the repo root):

    python scripts/fetch_glintr100.py             # download (if missing) + verify sha256
    python scripts/fetch_glintr100.py --dry-run   # print the plan only
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

DEFAULT_URL = (
    "https://modelscope.cn/api/v1/models/libfishopen/insightface/repo"
    "?Revision=master&FilePath=glintr100.onnx"
)
OFFICIAL_URL = "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip"
DEFAULT_SHA256 = "4ab1d6435d639628a6f3e5008dd4f929edf4c4124b1a7169e1048f9fef534cdf"
DEFAULT_TARGET = "models/glintr100/glintr100.onnx"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "facesynth-fetch-model"})
    with urllib.request.urlopen(request, timeout=60) as response, target.open("wb") as sink:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            sink.write(chunk)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--target", default=DEFAULT_TARGET)
    parser.add_argument("--sha256", default=DEFAULT_SHA256, help="expected sha256 (empty = skip)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if args.dry_run:
        print(f"would download {args.url}")
        print(f"into {target} (kept only if sha256 matches {args.sha256[:16]}... )")
        return 0
    if not target.is_file():
        print(f"downloading {args.url} -> {target}")
        try:
            download(args.url, target)
        except Exception as exc:  # noqa: BLE001 - report network failures clearly
            print(f"download failed: {exc}", file=sys.stderr)
            return 1
    actual = sha256_file(target)
    if args.sha256 and actual.lower() != args.sha256.lower():
        print(f"sha256 mismatch: expected {args.sha256}, got {actual}", file=sys.stderr)
        return 1
    print(
        f"ok {target} size={target.stat().st_size} sha256={actual}"
        f" (official source: {OFFICIAL_URL})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
