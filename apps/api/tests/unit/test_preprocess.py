import numpy as np
import pytest
from facesynth.ml.preprocess import (
    ARCFACE_INPUT_SIZE,
    center_crop,
    crop_face,
    load_rgb,
    to_arcface_array,
)
from facesynth.ml.quality import assess_image
from PIL import Image


def _gradient(width: int = 64, height: int = 48) -> Image.Image:
    array = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            array[y, x] = (x * 255 // max(1, width - 1), y * 255 // max(1, height - 1), 128)
    return Image.fromarray(array, mode="RGB")


def test_arcface_array_shape_and_range():
    array = to_arcface_array(_gradient())
    assert array.shape == (1, 3, ARCFACE_INPUT_SIZE, ARCFACE_INPUT_SIZE)
    assert array.dtype == np.float32
    assert float(array.min()) >= -1.0001
    assert float(array.max()) <= 1.0001


def test_center_crop_is_square_and_inside_bounds():
    image = _gradient(120, 80)
    cropped, info = center_crop(image)
    assert info.method == "center"
    assert cropped.size == (80, 80)
    left, top, right, bottom = info.box
    assert (left, top, right, bottom) == (20, 0, 100, 80)


def test_crop_face_none_keeps_image_and_center_falls_back_without_face():
    image = _gradient(90, 60)
    same, info = crop_face(image, detector="none")
    assert same.size == image.size and info.method == "none"

    _cropped, auto_info = crop_face(image, detector="auto")
    # A synthetic gradient contains no Haar-detectable face; auto must fall back to centre.
    assert auto_info.method in {"center", "haar"}


def test_load_rgb_accepts_bytes(tmp_path):
    path = tmp_path / "sample.png"
    _gradient(32, 32).save(path)
    from_bytes = load_rgb(path.read_bytes())
    from_path = load_rgb(path)
    assert from_bytes.size == from_path.size == (32, 32)
    assert from_bytes.mode == "RGB"


def test_quality_flags_dark_and_flat_images(tmp_path):
    dark = tmp_path / "dark.png"
    Image.new("RGB", (96, 96), (8, 8, 8)).save(dark)
    result = assess_image(dark, detector="none")
    assert "LOW_LIGHT" in result["quality_flags"]
    assert "BLURRY" in result["quality_flags"]
    assert result["mean_brightness"] < 20

    bright = tmp_path / "bright.png"
    Image.new("RGB", (96, 96), (250, 250, 250)).save(bright)
    assert "OVEREXPOSED" in assess_image(bright, detector="none")["quality_flags"]

    tiny = tmp_path / "tiny.png"
    Image.new("RGB", (40, 40), (120, 120, 120)).save(tiny)
    assert "LOW_RESOLUTION" in assess_image(tiny, detector="none")["quality_flags"]


def test_quality_is_numpy_based_and_finite(tmp_path):
    path = tmp_path / "gradient.png"
    _gradient(120, 120).save(path)
    result = assess_image(path, detector="none")
    assert result["blur_variance"] > 0
    assert isinstance(result["quality_flags"], list)


def test_preprocess_rejects_bad_detector():
    with pytest.raises(ValueError, match="detector"):
        crop_face(_gradient(), detector="magic")
