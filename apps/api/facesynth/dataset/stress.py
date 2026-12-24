"""Deterministic stress-factor probes (Stress-240) for a manifest.

For every *test-split* identity one deterministic image is degraded by each of the
eight factors (blur, jpeg, dark, bright, occlusion, lowres, rotate, noise). The
degraded probes are written under ``<out_dir>/<factor>/<label>.png`` and described by
a small JSON payload so the evaluator can score them against the original gallery.

These are *degradations of dataset images* (not newly generated faces): they only
simulate capture/quality failures to show which failure mode drives false rejects.
"""

from __future__ import annotations

import io
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .manifest import ManifestError

FACTORS: tuple[str, ...] = (
    "blur",
    "jpeg",
    "dark",
    "bright",
    "occlusion",
    "lowres",
    "rotate",
    "noise",
)

FACTOR_DESC: dict[str, str] = {
    "blur": "运动/失焦模糊（GaussianBlur radius 1.6）",
    "jpeg": "重度 JPEG 压缩（quality 16）",
    "dark": "低照度（亮度 ×0.42）",
    "bright": "过曝（亮度 ×1.45）",
    "occlusion": "右下 1/4 区域被遮挡（约 20% 面积）",
    "lowres": "分辨率降为 1/4 再放大回原尺寸",
    "rotate": "平面旋转 22°（边界灰填充）",
    "noise": "高斯噪声（σ=18）",
}


def degrade(image: Any, factor: str, *, seed: int = 0) -> Any:
    """Return a degraded RGB copy of ``image`` (PIL Image) for the given factor."""

    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

    img = image.convert("RGB")
    if factor == "blur":
        return img.filter(ImageFilter.GaussianBlur(radius=1.6))
    if factor == "jpeg":
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=16)
        buffer.seek(0)
        with Image.open(buffer) as decoded:
            return decoded.convert("RGB").copy()
    if factor == "dark":
        return ImageEnhance.Brightness(img).enhance(0.42)
    if factor == "bright":
        return ImageEnhance.Brightness(img).enhance(1.45)
    if factor == "occlusion":
        out = img.copy()
        width, height = out.size
        draw = ImageDraw.Draw(out)
        draw.rectangle(
            (int(width * 0.52), int(height * 0.50), width - 1, height - 1),
            fill=(90, 90, 92),
        )
        return out
    if factor == "lowres":
        width, height = img.size
        small = img.resize((max(4, width // 4), max(4, height // 4)), Image.BILINEAR)
        return small.resize((width, height), Image.BILINEAR)
    if factor == "rotate":
        return img.rotate(22, resample=Image.BILINEAR, expand=False, fillcolor=(96, 96, 96))
    if factor == "noise":
        import numpy as np

        rng = np.random.default_rng(seed)
        array = np.asarray(img, dtype=np.float32)
        noise = rng.normal(0.0, 18.0, array.shape).astype(np.float32)
        return Image.fromarray(np.clip(array + noise, 0.0, 255.0).astype(np.uint8), mode="RGB")
    raise ValueError(f"unknown stress factor {factor!r}; expected one of {FACTORS}")


def test_identities(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    identities = [item for item in manifest["identities"] if item.get("split") == "test"]
    if not identities:
        raise ManifestError("manifest has no test-split identities for stress probes")
    return identities


def generate_stress(
    manifest: dict[str, Any],
    data_root: str | Path,
    out_dir: str | Path,
    *,
    factors: tuple[str, ...] = FACTORS,
    seed: int = 20261012,
) -> dict[str, Any]:
    """Write degraded probes for each test identity and return the probe index."""

    from PIL import Image

    unknown = [f for f in factors if f not in FACTORS]
    if unknown:
        raise ValueError(f"unknown stress factors: {unknown}")
    root = Path(data_root)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    identities = test_identities(manifest)
    probes: list[dict[str, Any]] = []
    for identity_index, identity in enumerate(identities):
        images = sorted(identity["images"], key=lambda item: int(item.get("index", 0)))
        if not images:
            continue
        source = images[len(images) // 2]
        source_path = root / source["rel_path"]
        if not source_path.is_file():
            raise ManifestError(f"stress source image missing: {source_path}")
        with Image.open(source_path) as handle:
            base = handle.convert("RGB")
            for factor_index, factor in enumerate(factors):
                probe_seed = seed + identity_index * 1009 + factor_index
                degraded = degrade(base, factor, seed=probe_seed)
                target_dir = out_path / factor
                target_dir.mkdir(parents=True, exist_ok=True)
                target = target_dir / f"{identity['label']}.png"
                degraded.save(target, format="PNG")
                probes.append(
                    {
                        "factor": factor,
                        "identity": identity["label"],
                        "image_id": f"stress_{factor}_{identity['label']}",
                        "source_image": source["image_id"],
                        "source_path": source["rel_path"],
                        "path": target.relative_to(out_path).as_posix(),
                        "width": degraded.width,
                        "height": degraded.height,
                        "seed": probe_seed,
                    }
                )

    payload = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_id": manifest.get("dataset_id"),
        "manifest_sha256": manifest.get("manifest_sha256"),
        "seed": seed,
        "factors": list(factors),
        "factor_desc": {f: FACTOR_DESC[f] for f in factors},
        "counts": {
            "identities": len(identities),
            "factors": len(factors),
            "probes": len(probes),
        },
        "selection": (
            "one probe per test-split identity per factor; source image is the median-index "
            "image of that identity; gallery for evaluation excludes the source image"
        ),
        "probes": probes,
    }
    import json

    (out_path / "stress_probes.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return payload
