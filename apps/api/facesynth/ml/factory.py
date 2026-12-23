"""Embedder factory: maps CLI/API model names to embedder instances."""

from __future__ import annotations

from pathlib import Path

from .stub_backend import StubEmbedder

DEFAULT_ARCFACE_PATH = Path("models/buffalo_l/w600k_r50.onnx")
SUPPORTED_MODELS = ("stub", "arcface_r50")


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
    raise ValueError(f"unknown model {name!r}; supported: {', '.join(SUPPORTED_MODELS)}")
