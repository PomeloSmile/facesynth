"""Pair generation for verification protocols.

Genres: genuine pairs come from two images of the same identity; impostor
pairs come from images of two different identities. All pairs for a split are
generated deterministically from the manifest order.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Any


@dataclass(frozen=True)
class Pair:
    image_a: str
    image_b: str
    identity_a: str
    identity_b: str
    same_identity: bool

    @property
    def pair_id(self) -> str:
        return f"{self.image_a}:{self.image_b}"


@dataclass(frozen=True)
class PairSet:
    split: str
    genuine: tuple[Pair, ...]
    impostor: tuple[Pair, ...]

    def counts(self) -> dict[str, int]:
        return {"genuine": len(self.genuine), "impostor": len(self.impostor)}


def pairs_for_split(manifest: dict[str, Any], split: str) -> PairSet:
    if split not in ("calib", "test"):
        raise ValueError(f"split must be 'calib' or 'test', got {split!r}")
    groups: dict[str, list[str]] = defaultdict(list)
    for identity in manifest["identities"]:
        if identity["split"] != split:
            continue
        label = identity["label"]
        groups[label] = sorted(image["image_id"] for image in identity["images"])

    labels = sorted(groups)
    genuine: list[Pair] = []
    for label in labels:
        for image_a, image_b in combinations(groups[label], 2):
            genuine.append(Pair(image_a, image_b, label, label, True))

    impostor: list[Pair] = []
    for label_a, label_b in combinations(labels, 2):
        for image_a in groups[label_a]:
            for image_b in groups[label_b]:
                impostor.append(Pair(image_a, image_b, label_a, label_b, False))

    return PairSet(split=split, genuine=tuple(genuine), impostor=tuple(impostor))


def expected_pair_counts(n_identities: int, images_per_identity: int) -> dict[str, int]:
    """Closed forms used in the protocol docs and tests."""

    if n_identities < 1 or images_per_identity < 1:
        raise ValueError("counts require positive integers")
    per = images_per_identity
    genuine = n_identities * per * (per - 1) // 2
    impostor = (n_identities * (n_identities - 1) // 2) * per * per
    return {"genuine": genuine, "impostor": impostor}
