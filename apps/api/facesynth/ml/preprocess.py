"""Image loading, optional face cropping and ArcFace input preprocessing."""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

ARCFACE_INPUT_SIZE = 112
_HAAR_FILES = (
    "haarcascade_frontalface_default.xml",
    "haarcascade_frontalface_alt2.xml",
)


@dataclass(frozen=True)
class CropInfo:
    method: str
    box: tuple[int, int, int, int] | None = None

    def to_dict(self) -> dict[str, object]:
        return {"method": self.method, "box": list(self.box) if self.box else None}


def load_rgb(source: str | Path | bytes) -> Image.Image:
    """Open an image path or raw bytes as an RGB Pillow image (EXIF-aware)."""

    if isinstance(source, (bytes, bytearray)):
        with Image.open(io.BytesIO(source)) as raw:
            image = ImageOps.exif_transpose(raw).convert("RGB")
    else:
        with Image.open(Path(source)) as raw:
            image = ImageOps.exif_transpose(raw).convert("RGB")
    return image


def _square_box(
    cx: float, cy: float, half: float, width: int, height: int
) -> tuple[int, int, int, int]:
    left = int(round(max(0.0, cx - half)))
    top = int(round(max(0.0, cy - half)))
    right = int(round(min(float(width), cx + half)))
    bottom = int(round(min(float(height), cy + half)))
    if right - left < 2 or bottom - top < 2:
        side = min(width, height)
        left = (width - side) // 2
        top = (height - side) // 2
        right = left + side
        bottom = top + side
    return left, top, right, bottom


def center_crop(image: Image.Image) -> tuple[Image.Image, CropInfo]:
    width, height = image.size
    side = min(width, height)
    left = (width - side) // 2
    top = (height - side) // 2
    box = (left, top, left + side, top + side)
    return image.crop(box), CropInfo(method="center", box=box)


def _haar_crop(image: Image.Image, min_face_px: int) -> tuple[Image.Image, CropInfo] | None:
    try:
        import cv2  # type: ignore[import-not-found]
        import numpy as np
    except ImportError:
        return None
    if not hasattr(cv2, "CascadeClassifier"):
        # OpenCV 5 removed CascadeClassifier; the optional detector is unavailable there.
        return None
    for name in _HAAR_FILES:
        cascade_path = Path(cv2.data.haarcascades) / name
        if not cascade_path.is_file():
            continue
        classifier = cv2.CascadeClassifier(str(cascade_path))
        if classifier.empty():
            continue
        rgb = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY)
        faces = classifier.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(min_face_px, min_face_px)
        )
        if len(faces) == 0:
            return None
        x, y, w, h = max(faces, key=lambda box: int(box[2]) * int(box[3]))
        cx = float(x) + float(w) / 2.0
        cy = float(y) + float(h) / 2.0
        half = float(max(w, h)) * 0.75
        box = _square_box(cx, cy, half, image.width, image.height)
        return image.crop(box), CropInfo(method="haar", box=box)
    return None


def crop_face(
    image: Image.Image,
    *,
    detector: str = "auto",
    min_face_px: int = 24,
) -> tuple[Image.Image, CropInfo]:
    """Crop to a square face region.

    ``detector`` is one of ``none`` (use the image as-is), ``center`` (centre
    square crop) or ``auto`` (Haar cascade when OpenCV 4.x is importable and a
    face is found, otherwise centre crop). The method actually used is returned
    so runs can record how images were aligned.
    """

    if detector not in {"auto", "center", "none"}:
        raise ValueError(f"detector must be auto, center or none, got {detector!r}")
    if detector == "none":
        return image, CropInfo(method="none", box=(0, 0, image.width, image.height))
    if detector == "auto":
        found = _haar_crop(image, min_face_px)
        if found is not None:
            return found
    return center_crop(image)


def to_arcface_array(image: Image.Image, size: int = ARCFACE_INPUT_SIZE):
    """Return a ``(1, 3, size, size)`` float32 NCHW array in [-1, 1] (RGB)."""

    import numpy as np

    resized = image.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    array = np.asarray(resized, dtype=np.float32)
    array = (array - 127.5) / 127.5
    return np.transpose(array, (2, 0, 1))[np.newaxis, ...].astype(np.float32, copy=False)


def prepare_arcface(
    source: str | Path | bytes,
    *,
    detector: str = "auto",
    size: int = ARCFACE_INPUT_SIZE,
):
    """Load, optionally crop and convert an image for ArcFace ONNX inference."""

    image = load_rgb(source)
    cropped, info = crop_face(image, detector=detector)
    return to_arcface_array(cropped, size=size), info
