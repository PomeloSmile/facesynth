"""Embedder factory: maps CLI/API model names to embedder instances."""

from __future__ import annotations

from pathlib import Path

from .stub_backend import StubEmbedder

DEFAULT_ARCFACE_PATH = Path("models/buffalo_l/w600k_r50.onnx")
DEFAULT_GLINTR_PATH = Path("models/glintr100/glintr100.onnx")
SUPPORTED_MODELS = ("stub", "arcface_r50", "arcface_r100")

_GLINTR_NOTE = (
    "InsightFace GlintR100 (glintr100.onnx, ResNet100 trained on Glint360K); "
    "512-d, 112x112, same ArcFace preprocessing; second comparison model (CPU inference only)"
)


def create_embedder(
    name: str,
    model_path: str | Path | None = None,
    *,
    detector: str = "auto",
    expected_sha256: str | None = None,
):
    key = (name or "").strip().lower()
    if key == "stub":
        return StubEmbedder()
    if key in {"arcface_r50", "arcface"}:
        from .arcface import ArcFaceOnnxEmbedder

        path = Path(model_path) if model_path else DEFAULT_ARCFACE_PATH
        return ArcFaceOnnxEmbedder(path, detector=detector, expected_sha256=expected_sha256)
    if key in {"arcface_r100", "glintr100"}:
        from .arcface import ArcFaceOnnxEmbedder

        path = Path(model_path) if model_path else DEFAULT_GLINTR_PATH
        return ArcFaceOnnxEmbedder(
            path,
            detector=detector,
            expected_sha256=expected_sha256,
            model_id="arcface_r100",
            note=_GLINTR_NOTE,
        )
    raise ValueError(f"unknown model {name!r}; supported: {', '.join(SUPPORTED_MODELS)}")
