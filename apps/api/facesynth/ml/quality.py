"""Image quality heuristics used for soft review flags (not identity decisions)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageFilter

from .preprocess import load_rgb

DEFAULT_THRESHOLDS: dict[str, float] = {
    "illum_min": 50.0,
    "illum_max": 210.0,
    "blur_var_min": 50.0,
}


def _laplacian_variance(image: Image.Image):
    import numpy as np

    gray = np.asarray(image.convert("L"), dtype=np.float32)
    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return 0.0
    kernel = np.array([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.float32)
    padded = np.pad(gray, 1, mode="edge")
    windows = (
        padded[:-2, :-2] * kernel[0, 0]
        + padded[:-2, 1:-1] * kernel[0, 1]
        + padded[:-2, 2:] * kernel[0, 2]
        + padded[1:-1, :-2] * kernel[1, 0]
        + padded[1:-1, 1:-1] * kernel[1, 1]
        + padded[1:-1, 2:] * kernel[1, 2]
        + padded[2:, :-2] * kernel[2, 0]
        + padded[2:, 1:-1] * kernel[2, 1]
        + padded[2:, 2:] * kernel[2, 2]
    )
    return float(windows.var())


def assess_image(
    source: str | Path | bytes,
    *,
    thresholds: dict[str, float] | None = None,
    detector: str = "auto",
) -> dict[str, Any]:
    """Return brightness / blur statistics and soft quality flags.

    Flags never reject a pair on their own; ``decide_verify`` turns an otherwise
    accepted pair with flags into REVIEW when quality gating is enabled.
    """

    limits = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    image = load_rgb(source)
    if detector != "none":
        from .preprocess import crop_face

        image, _info = crop_face(image, detector=detector)
    small = image.resize((min(image.width, 256), min(image.height, 256)))
    gray = small.convert("L")
    import numpy as np

    mean = float(np.asarray(gray, dtype=np.float32).mean())
    blur_var = _laplacian_variance(small.filter(ImageFilter.GaussianBlur(radius=0.5)))
    flags: list[str] = []
    if mean < limits["illum_min"]:
        flags.append("LOW_LIGHT")
    if mean > limits["illum_max"]:
        flags.append("OVEREXPOSED")
    if blur_var < limits["blur_var_min"]:
        flags.append("BLURRY")
    if min(image.width, image.height) < 64:
        flags.append("LOW_RESOLUTION")
    return {
        "mean_brightness": round(float(mean), 2),
        "blur_variance": round(float(blur_var), 2),
        "width": image.width,
        "height": image.height,
        "quality_flags": flags,
    }
