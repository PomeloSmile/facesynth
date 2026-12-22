"""Deterministic stub embedder for CI and pipeline smoke tests.

Reads the 24x24 PPM stub images and returns L2-normalised 48-d vectors built
from 4x4 grid means of RGB. It is a pipeline fixture, NOT a face model.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

from ..dataset.stub import STUB_SIZE

MODEL_ID = "stub"
EMBEDDING_DIM = 48
_GRID = 4
_CELL = STUB_SIZE // _GRID
_WHITESPACE = b" \t\r\n"


def read_ppm(path: str | Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Parse a binary P6 PPM (maxval 255) without third-party dependencies."""

    data = Path(path).read_bytes()
    length = len(data)
    position = 0

    def next_token() -> bytes:
        nonlocal position
        while position < length:
            byte = data[position]
            if byte in _WHITESPACE:
                position += 1
            elif byte == ord("#"):
                while position < length and data[position] not in (10, 13):
                    position += 1
            else:
                break
        start = position
        while position < length and data[position] not in _WHITESPACE:
            position += 1
        return data[start:position]

    magic = next_token()
    if magic != b"P6":
        raise ValueError(f"unsupported PPM magic: {magic!r}")
    width = int(next_token())
    height = int(next_token())
    maxval = int(next_token())
    if maxval != 255:
        raise ValueError(f"only 8-bit PPM (maxval 255) is supported, got {maxval}")
    if position >= length or data[position] not in _WHITESPACE:
        raise ValueError("malformed PPM header")
    position += 1
    payload = data[position:]
    expected = width * height * 3
    if len(payload) != expected:
        raise ValueError(f"PPM payload size mismatch: expected {expected}, got {len(payload)}")
    pixels = [
        (payload[index], payload[index + 1], payload[index + 2]) for index in range(0, expected, 3)
    ]
    return width, height, pixels


class StubEmbedder:
    """Deterministic 48-d grid-mean embedder for stub images."""

    model_id = MODEL_ID
    dim = EMBEDDING_DIM
    input_size = STUB_SIZE

    def meta(self) -> dict[str, object]:
        return {
            "model_id": self.model_id,
            "dim": self.dim,
            "input_size": self.input_size,
            "note": "stub pipeline embedder; NOT a face recognition model",
        }

    def embed_file(self, path: str | Path) -> tuple[float, ...]:
        width, height, pixels = read_ppm(path)
        if width != STUB_SIZE or height != STUB_SIZE:
            raise ValueError(f"stub image must be {STUB_SIZE}x{STUB_SIZE}, got {width}x{height}")
        vector: list[float] = []
        for grid_y in range(_GRID):
            for grid_x in range(_GRID):
                sums = [0, 0, 0]
                for y in range(grid_y * _CELL, (grid_y + 1) * _CELL):
                    row_offset = y * width
                    for x in range(grid_x * _CELL, (grid_x + 1) * _CELL):
                        red, green, blue = pixels[row_offset + x]
                        sums[0] += red
                        sums[1] += green
                        sums[2] += blue
                count = _CELL * _CELL
                vector.extend(total / count for total in sums)
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0.0:
            raise ValueError("zero-norm stub embedding")
        return tuple(value / norm for value in vector)

    def embed_many(self, paths: Sequence[str | Path]) -> list[tuple[float, ...]]:
        return [self.embed_file(path) for path in paths]
