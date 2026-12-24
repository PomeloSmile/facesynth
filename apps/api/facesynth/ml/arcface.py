"""ArcFace R50 (InsightFace ``w600k_r50.onnx``) embedder, CPU ONNX Runtime.

The model file is never committed. Fetch it with ``scripts/fetch_models.py``
(official InsightFace release) and keep it under ``models/buffalo_l/``.
Preprocessing follows InsightFace ``ArcFaceONNX``: RGB, 112x112, (x-127.5)/127.5,
NCHW float32; the 512-d output is L2-normalised so cosine similarity is a dot
product.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .preprocess import ARCFACE_INPUT_SIZE, CropInfo, load_rgb, prepare_arcface


class ModelFileError(RuntimeError):
    """Raised when the ONNX model is missing, unreadable or fails its hash check."""


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ArcFaceOnnxEmbedder:
    model_id = "arcface_r50"
    dim = 512
    input_size = ARCFACE_INPUT_SIZE
    note = "InsightFace ArcFace R50 (w600k_r50.onnx); inference only, no training"

    def __init__(
        self,
        model_path: str | Path,
        *,
        detector: str = "auto",
        expected_sha256: str | None = None,
        provider: str = "CPUExecutionProvider",
        model_id: str | None = None,
        note: str | None = None,
    ) -> None:
        self.model_path = Path(model_path)
        self.detector = detector
        self.provider = provider
        self.crop_methods: dict[str, str] = {}
        if model_id:
            self.model_id = model_id
        if note:
            self.note = note
        try:
            import numpy as np  # noqa: F401
            import onnxruntime as ort  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - depends on optional extras
            raise ModelFileError(
                "onnxruntime and numpy are required for ArcFace: "
                "pip install -e '.[ml]' (or pip install onnxruntime numpy)"
            ) from exc
        if not self.model_path.is_file():
            raise ModelFileError(
                f"ArcFace model not found: {self.model_path}. Run scripts/fetch_models.py "
                "or pass --model-path."
            )
        self.model_sha256 = file_sha256(self.model_path)
        if expected_sha256 and expected_sha256.lower() != self.model_sha256:
            raise ModelFileError(
                f"model sha256 mismatch: expected {expected_sha256}, got {self.model_sha256}"
            )
        try:
            # The exported graph declares a fixed batch-1 output shape; batching with
            # a larger batch still works but onnxruntime logs a warning per batch.
            # Set log severity to ERROR so CLI output stays readable.
            options = ort.SessionOptions()
            options.log_severity_level = 3
            self._session = ort.InferenceSession(
                str(self.model_path), sess_options=options, providers=[provider]
            )
        except Exception as exc:  # noqa: BLE001 - surface SDK errors clearly
            raise ModelFileError(f"failed to load ONNX model {self.model_path}: {exc}") from exc
        inputs = self._session.get_inputs()
        if not inputs:
            raise ModelFileError("ONNX model has no inputs")
        self._input_name = inputs[0].name

    def meta(self) -> dict[str, Any]:
        return {
            "model_id": self.model_id,
            "dim": self.dim,
            "input_size": self.input_size,
            "model_sha256": self.model_sha256,
            "provider": self.provider,
            "detector": self.detector,
            "preprocess": "RGB, 112x112, (x-127.5)/127.5, NCHW float32, L2-normalised",
            "note": self.note,
        }

    def _run(self, batch: Sequence[Any]) -> list[tuple[float, ...]]:
        import numpy as np

        stacked = np.concatenate(list(batch), axis=0).astype(np.float32, copy=False)
        outputs = self._session.run(None, {self._input_name: stacked})
        if not outputs:
            raise RuntimeError("ONNX model returned no outputs")
        embeddings = np.asarray(outputs[0], dtype=np.float32)
        if embeddings.ndim != 2 or embeddings.shape[1] != self.dim:
            raise RuntimeError(
                f"unexpected ArcFace output shape {embeddings.shape}; expected (N, {self.dim})"
            )
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        if np.any(norms == 0):
            raise RuntimeError("ArcFace produced a zero-norm embedding")
        embeddings = embeddings / norms
        return [tuple(float(value) for value in row) for row in embeddings]

    def embed_image(self, source: str | Path | bytes, *, detector: str | None = None):
        array, info = prepare_arcface(
            source, detector=detector or self.detector, size=self.input_size
        )
        vector = self._run([array])[0]
        return vector, info

    def embed_file(self, path: str | Path) -> tuple[float, ...]:
        vector, info = self.embed_image(path)
        self.crop_methods[str(path)] = info.method
        return vector

    def embed_files(
        self, paths: Sequence[str | Path], *, batch_size: int = 16
    ) -> list[tuple[float, ...]]:
        vectors: list[tuple[float, ...]] = []
        for start in range(0, len(paths), batch_size):
            chunk = paths[start : start + batch_size]
            arrays = []
            for path in chunk:
                array, info = prepare_arcface(path, detector=self.detector, size=self.input_size)
                arrays.append(array)
                self.crop_methods[str(path)] = info.method
            vectors.extend(self._run(arrays))
        return vectors

    def embed_many(self, paths: Sequence[str | Path]) -> list[tuple[float, ...]]:
        return self.embed_files(paths)


def crop_info_for(source: str | Path, detector: str = "auto") -> CropInfo:
    """Utility used by the API to report how an upload would be cropped."""

    image = load_rgb(source)
    from .preprocess import crop_face

    return crop_face(image, detector=detector)[1]
