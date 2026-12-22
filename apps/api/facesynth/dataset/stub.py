"""Deterministic stub dataset for CI and pipeline tests.

This is NOT face data. Each identity is a coloured blob with three variants
(brightness / horizontal shift). It exists only to exercise manifests, splits,
pair generation, calibration and artifacts without downloading models or data.
Metrics produced from it must never be reported as face-recognition accuracy.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from ..domain.splits import split_by_identity
from .manifest import build_manifest, save_manifest

STUB_SIZE = 24
STUB_PALETTE: tuple[tuple[int, int, int], ...] = (
    (216, 64, 64),
    (60, 176, 92),
    (64, 112, 220),
    (226, 188, 56),
    (172, 82, 208),
    (58, 196, 198),
)
# (brightness, x shift)
STUB_VARIANTS: tuple[tuple[float, int], ...] = ((1.0, -1), (0.82, 0), (1.12, 1))


def _clamp(value: float) -> int:
    return max(0, min(255, int(round(value))))


def render_stub_ppm(color: tuple[int, int, int], brightness: float, shift: int) -> bytes:
    """Render a 24x24 P6 image: dark background, coloured oval face, eyes, mouth."""

    width = height = STUB_SIZE
    pixels = bytearray()
    background = (26, 28, 32)
    face = tuple(_clamp(channel * brightness) for channel in color)
    hair = tuple(_clamp(channel * 0.45) for channel in color)
    center_x = width / 2.0 + shift
    center_y = height / 2.0 + 1.0
    radius_x = 7.0
    radius_y = 9.0

    for y in range(height):
        for x in range(width):
            red, green, blue = background
            px = x + 0.5
            py = y + 0.5
            dx = (px - center_x) / radius_x
            dy = (py - center_y) / radius_y
            if dx * dx + dy * dy <= 1.0:
                red, green, blue = face
                if y <= 8:
                    red, green, blue = hair
                for eye_x in (center_x - 3.0, center_x + 3.0):
                    if abs(px - eye_x) < 1.0 and abs(py - (center_y - 2.0)) < 1.0:
                        red, green, blue = (18, 18, 20)
                if abs(px - center_x) <= 3.0 and abs(py - (center_y + 4.0)) <= 0.6:
                    red, green, blue = (30, 20, 20)
            pixels.extend((red, green, blue))

    header = f"P6\n{width} {height}\n255\n".encode("ascii")
    return header + bytes(pixels)


def make_stub_dataset(
    root: str | Path,
    *,
    seed: int = 7,
    dataset_id: str = "stub-mini-v1",
    n_identities: int = 6,
    calib_ratio: float = 4 / 6,
) -> dict[str, Any]:
    """Write stub images + manifest under ``root`` and return the manifest."""

    if n_identities < 2 or n_identities > len(STUB_PALETTE):
        raise ValueError(f"n_identities must be between 2 and {len(STUB_PALETTE)}")
    if n_identities % 2 != 0:
        raise ValueError("n_identities must be even so the stub split is balanced")

    root_path = Path(root)
    (root_path / "images").mkdir(parents=True, exist_ok=True)
    labels = [f"stub_id_{index:02d}" for index in range(n_identities)]
    split = split_by_identity(labels, calib_ratio=calib_ratio, seed=seed)
    split_map = {label: "calib" for label in split.calib_ids}
    split_map.update({label: "test" for label in split.test_ids})

    identities: list[dict[str, Any]] = []
    for index, label in enumerate(labels):
        color = STUB_PALETTE[index]
        image_dir = root_path / "images" / label
        image_dir.mkdir(parents=True, exist_ok=True)
        images: list[dict[str, Any]] = []
        for variant_index, (brightness, shift) in enumerate(STUB_VARIANTS):
            payload = render_stub_ppm(color, brightness, shift)
            rel_path = f"images/{label}/{variant_index}.ppm"
            (root_path / rel_path).write_bytes(payload)
            images.append(
                {
                    "image_id": f"{label}_{variant_index}",
                    "index": variant_index,
                    "rel_path": rel_path,
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "width": STUB_SIZE,
                    "height": STUB_SIZE,
                }
            )
        identities.append({"label": label, "split": split_map[label], "images": images})

    manifest = build_manifest(
        dataset_id=dataset_id,
        name="Stub Mini (pipeline smoke only; not a face dataset)",
        preset="stub-mini",
        seed=seed,
        source={
            "name": "facesynth.dataset.stub",
            "license": "project code; synthetic colour blobs, no personal data",
            "citation": "none",
        },
        selection={
            "identities": n_identities,
            "images_per_identity": len(STUB_VARIANTS),
            "split": "identity-level",
            "purpose": "CI and pipeline smoke tests only; never report accuracy from this data",
        },
        identities=identities,
    )
    save_manifest(root_path / "manifest.json", manifest)
    return manifest
