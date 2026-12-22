"""Download DigiFace-1M parts (course, non-commercial research use).

Source: https://github.com/microsoft/DigiFace1M
License: Research Use of Data Agreement v1.0 (see the repository LICENSE).
The dataset is synthetic; still, do not commit raw images to this repo.

Examples:
    python scripts/download_digiface.py --part 1 --dry-run
    python scripts/download_digiface.py --part 1 --dest data/raw/digiface
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
import zipfile
from collections.abc import Sequence
from pathlib import Path

BASE_URL = "https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/"
PARTS: dict[str, tuple[str, str]] = {
    "1": ("subjects_0-1999_72_imgs.zip", "72 images/identity, identities 0-1999"),
    "2": ("subjects_2000-3999_72_imgs.zip", "72 images/identity, identities 2000-3999"),
    "3": ("subjects_4000-5999_72_imgs.zip", "72 images/identity, identities 4000-5999"),
    "4": ("subjects_6000-7999_72_imgs.zip", "72 images/identity, identities 6000-7999"),
    "5": ("subjects_8000-9999_72_imgs.zip", "72 images/identity, identities 8000-9999"),
    "6": ("subjects_100000-133332_5_imgs.zip", "5 images/identity, identities 100000-133332"),
    "7": ("subjects_133333-166665_5_imgs.zip", "5 images/identity, identities 133333-166665"),
    "8": ("subjects_166666-199998_5_imgs.zip", "5 images/identity, identities 166666-199998"),
}


def download(url: str, destination: Path, *, chunk_size: int = 1 << 20) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    with urllib.request.urlopen(url, timeout=60) as response:
        total_header = response.headers.get("Content-Length")
        total = int(total_header) if total_header and total_header.isdigit() else None
        received = 0
        with temporary.open("wb") as handle:
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                handle.write(chunk)
                received += len(chunk)
                if total:
                    print(f"\r  {received / 1e6:7.1f} / {total / 1e6:7.1f} MB", end="", flush=True)
        if total:
            print()
    temporary.replace(destination)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--part", nargs="+", required=True, choices=sorted(PARTS), help="part number(s)"
    )
    parser.add_argument("--dest", default="data/raw/digiface", help="download directory")
    parser.add_argument("--dry-run", action="store_true", help="print URLs and exit")
    parser.add_argument("--keep-zip", action="store_true", help="keep the .zip after extracting")
    args = parser.parse_args(argv)

    dest = Path(args.dest)
    print("DigiFace-1M is licensed for non-commercial research (R-UDA).")
    print("Do not redistribute raw images; do not commit them to the repository.")
    for part in args.part:
        filename, note = PARTS[part]
        url = BASE_URL + filename
        target = dest / filename
        print(f"\npart {part}: {filename}\n  {note}\n  {url}\n  -> {target}")
        if args.dry_run:
            continue
        if target.exists():
            print("  already exists, skipping download")
        else:
            download(url, target)
        if not zipfile.is_zipfile(target):
            print(f"  ERROR: {target} is not a valid zip file", file=sys.stderr)
            return 1
        extract_dir = dest / filename.removesuffix(".zip")
        with zipfile.ZipFile(target) as archive:
            archive.extractall(extract_dir)
        print(f"  extracted -> {extract_dir}")
        if not args.keep_zip:
            target.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
