"""Inspect a downloaded synthetic dataset directory before writing a reader.

Usage:
    python scripts/inspect_digiface.py --root data/raw/digiface
    python scripts/inspect_digiface.py --root data/stub-mini --min-per-id 3

It does not assume a fixed folder layout: it scans for directories that
directly contain image files and reports counts. This is the quickest way to
find out whether DigiFace-1M extracted as ``<root>/<identity>/*.png`` or with an
extra wrapper folder, and whether each identity really has enough images.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".jpe", ".bmp", ".ppm", ".webp"}


def _image_files(directory: Path) -> list[Path]:
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


def scan(root: Path) -> list[tuple[Path, list[Path]]]:
    if not root.is_dir():
        raise FileNotFoundError(f"dataset root does not exist or is not a directory: {root}")
    candidates: list[Path] = [root]
    candidates.extend(path for path in root.rglob("*") if path.is_dir())
    groups: list[tuple[Path, list[Path]]] = []
    for directory in candidates:
        images = _image_files(directory)
        if images:
            groups.append((directory, images))
    return groups


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="dataset root (e.g. data/raw/digiface)")
    parser.add_argument("--min-per-id", type=int, default=12, help="minimum images per identity")
    parser.add_argument("--show", type=int, default=8, help="how many sample folders to print")
    args = parser.parse_args(argv)

    root = Path(args.root)
    try:
        groups = scan(root)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not groups:
        print(f"no image files found under {root}", file=sys.stderr)
        return 1

    counts = [len(images) for _, images in groups]
    print(f"root: {root.resolve()}")
    print(f"folders containing images (candidate identities): {len(groups)}")
    print(f"total image files: {sum(counts)}")
    print(
        f"images per folder: min={min(counts)} median={statistics.median(counts)} max={max(counts)}"
    )
    suffixes = Counter(image.suffix.lower() for _, images in groups for image in images)
    print("file types: " + ", ".join(f"{key}={value}" for key, value in sorted(suffixes.items())))

    too_few = [
        (directory, len(images)) for directory, images in groups if len(images) < args.min_per_id
    ]
    print(f"folders with fewer than {args.min_per_id} images: {len(too_few)}")
    for directory, count in too_few[: args.show]:
        print(f"  - {directory.relative_to(root)}: {count}")

    print(f"\nfirst {min(args.show, len(groups))} folders:")
    for directory, images in groups[: args.show]:
        relative = directory.relative_to(root)
        print(f"  - {relative if str(relative) != '.' else '<root>'}  ({len(images)} images)")
        for image in images[:2]:
            print(f"      {image.name}")

    depth = min(len(directory.relative_to(root).parts) for directory, _ in groups)
    print(f"\nminimum folder depth under root: {depth}")
    print("next: check the layout above, then write/adapt the reader in dataset/digiface.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
