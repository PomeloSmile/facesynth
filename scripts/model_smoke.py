"""Real-model wiring smoke test: no dataset, no accuracy claim.

Builds two deterministic synthetic *texture* images (procedural patterns, not faces),
embeds them with the real ONNX model through the normal factory, and asserts that the
wiring works: 512-d output, L2-normalised, deterministic, finite, and (optionally)
that the model file matches the expected sha256.

Used by the ``model-smoke`` GitHub Actions workflow so that the real inference path is
exercised in CI without shipping weights or face data in the repository.
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
from pathlib import Path


def _pattern(path: Path, seed: int) -> None:
    from PIL import Image

    image = Image.new("RGB", (112, 112))
    pixels = image.load()
    for y in range(112):
        for x in range(112):
            pixels[x, y] = (
                (x * 3 + y * 5 + seed * 40) % 256,
                (x * 7 + seed * 20) % 256,
                (y * 11) % 256,
            )
    image.save(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-path", default="models/buffalo_l/w600k_r50.onnx")
    parser.add_argument(
        "--model", default="arcface_r50", help="factory key (arcface_r50 | arcface_r100)"
    )
    parser.add_argument("--expected-sha256", default=None)
    args = parser.parse_args(argv)

    try:
        from facesynth.ml.factory import create_embedder
    except ImportError as exc:  # pragma: no cover - CI installs the package
        print(f"facesynth not importable: {exc}", file=sys.stderr)
        return 2

    embedder = create_embedder(
        args.model, args.model_path, detector="center", expected_sha256=args.expected_sha256
    )
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for index in range(2):
            path = Path(tmp) / f"pattern_{index}.png"
            _pattern(path, index)
            paths.append(path)
        first, second = embedder.embed_files(paths)
        again = embedder.embed_files([paths[0]])[0]

    dim = len(first)
    norm = math.sqrt(sum(v * v for v in first))
    deterministic = all(abs(a - b) < 1e-6 for a, b in zip(first, again, strict=True))
    finite = all(math.isfinite(v) for v in first)
    cosine = sum(a * b for a, b in zip(first, second, strict=True))

    ok = dim == 512 and abs(norm - 1.0) < 1e-3 and deterministic and finite
    print(
        f"model-smoke {'OK' if ok else 'FAILED'}: model_id={embedder.model_id} "
        f"dim={dim} norm={norm:.6f} deterministic={deterministic} finite={finite} "
        f"cosine(p0,p1)={cosine:.4f} sha256={getattr(embedder, 'model_sha256', '?')[:16]}..."
    )
    print("note: procedural textures only - this proves the inference wiring, not accuracy")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
