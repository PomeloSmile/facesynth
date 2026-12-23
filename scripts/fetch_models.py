"""Download the ArcFace R50 model (InsightFace buffalo_l) and record its hash.

Usage (from the repo root):

    python scripts/fetch_models.py            # download + extract w600k_r50.onnx
    python scripts/fetch_models.py --dry-run  # print the plan only

The weights are never committed: ``models/`` is git-ignored and only the lock file
(``models.lock.json`` with sha256 + source URL) belongs in the repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

BUFFALO_URL = "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip"
TARGET_MEMBER = "w600k_r50.onnx"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "facesynth-fetch-models"})
    with urllib.request.urlopen(request, timeout=60) as response, target.open("wb") as sink:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            sink.write(chunk)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=BUFFALO_URL, help="buffalo_l.zip source URL")
    parser.add_argument("--dest", default="models/buffalo_l", help="extraction directory")
    parser.add_argument("--keep-zip", action="store_true", help="keep the downloaded archive")
    parser.add_argument("--sha256", default=None, help="expected sha256 of w600k_r50.onnx")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    dest = Path(args.dest)
    target = dest / TARGET_MEMBER
    archive = dest.parent / "buffalo_l.zip"
    if args.dry_run:
        print(f"would download {args.url}")
        print(f"would extract {TARGET_MEMBER} -> {target}")
        print("would write models.lock.json with sha256, size and source URL")
        return 0
    if not target.is_file():
        if not archive.is_file():
            print(f"downloading {args.url} -> {archive}")
            try:
                download(args.url, archive)
            except Exception as exc:  # noqa: BLE001 - report network failures clearly
                print(f"download failed: {exc}", file=sys.stderr)
                return 1
        with zipfile.ZipFile(archive) as bundle:
            names = {Path(name).name: name for name in bundle.namelist()}
            if TARGET_MEMBER not in names:
                print(
                    f"{TARGET_MEMBER} not found in {archive}; members: {sorted(names)[:12]}",
                    file=sys.stderr,
                )
                return 1
            dest.mkdir(parents=True, exist_ok=True)
            with bundle.open(names[TARGET_MEMBER]) as source, target.open("wb") as sink:
                while True:
                    chunk = source.read(1 << 20)
                    if not chunk:
                        break
                    sink.write(chunk)
        if not args.keep_zip:
            archive.unlink(missing_ok=True)

    digest = sha256_file(target)
    if args.sha256 and args.sha256.lower() != digest:
        print(f"sha256 mismatch: expected {args.sha256}, got {digest}", file=sys.stderr)
        return 1
    lock = {
        "model_id": "arcface_r50",
        "file": target.as_posix(),
        "sha256": digest,
        "size_bytes": target.stat().st_size,
        "source_url": args.url,
        "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "license_note": "InsightFace buffalo_l weights are released for non-commercial research.",
    }
    lock_path = Path("models.lock.json")
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"model ready: {target}")
    print(f"sha256: {digest}")
    print(f"lock written: {lock_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
