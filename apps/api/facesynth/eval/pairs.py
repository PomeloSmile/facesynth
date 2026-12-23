"""Pair generation for verification protocols.

Genres: genuine pairs come from two images of the same identity; impostor
pairs come from images of two different identities. All pairs for a split are
generated deterministically from the manifest order.
"""

from __future__ import annotations

import random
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
    impostor_sampled: bool = False
    impostor_total: int | None = None

    def counts(self) -> dict[str, int]:
        return {"genuine": len(self.genuine), "impostor": len(self.impostor)}


def _impostor_pair_at(blocks: list[tuple[str, str, list[str], list[str], int]], index: int) -> Pair:
    for label_a, label_b, images_a, images_b, offset in blocks:
        size = len(images_a) * len(images_b)
        if index < offset + size:
            position = index - offset
            image_a = images_a[position // len(images_b)]
            image_b = images_b[position % len(images_b)]
            return Pair(image_a, image_b, label_a, label_b, False)
    raise IndexError(index)


def pairs_for_split(
    manifest: dict[str, Any],
    split: str,
    *,
    max_impostor_pairs: int | None = None,
    seed: int = 20261012,
) -> PairSet:
    """Build genuine and impostor pairs for a split.

    ``max_impostor_pairs`` caps the impostor set with deterministic sampling
    (without replacement). Pair-level metrics on large identity pools would
    otherwise be dominated by O(N^2) impostor pairs and take minutes in pure
    Python; capping only changes the impostor sample size, never the genuine
    pairs. When the full set is smaller than the cap nothing is sampled.
    """

    if split not in ("calib", "test"):
        raise ValueError(f"split must be 'calib' or 'test', got {split!r}")
    if max_impostor_pairs is not None and max_impostor_pairs < 1:
        raise ValueError("max_impostor_pairs must be >= 1")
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

    total_impostor = 0
    blocks: list[tuple[str, str, list[str], list[str], int]] = []
    for label_a, label_b in combinations(labels, 2):
        images_a = groups[label_a]
        images_b = groups[label_b]
        blocks.append((label_a, label_b, images_a, images_b, total_impostor))
        total_impostor += len(images_a) * len(images_b)

    if max_impostor_pairs is not None and total_impostor > max_impostor_pairs:
        chosen = sorted(random.Random(seed).sample(range(total_impostor), max_impostor_pairs))
        impostor = [_impostor_pair_at(blocks, index) for index in chosen]
        return PairSet(
            split=split,
            genuine=tuple(genuine),
            impostor=tuple(impostor),
            impostor_sampled=True,
            impostor_total=total_impostor,
        )

    impostor = []
    for label_a, label_b in combinations(labels, 2):
        for image_a in groups[label_a]:
            for image_b in groups[label_b]:
                impostor.append(Pair(image_a, image_b, label_a, label_b, False))
    return PairSet(
        split=split,
        genuine=tuple(genuine),
        impostor=tuple(impostor),
        impostor_sampled=False,
        impostor_total=total_impostor,
    )


def expected_pair_counts(n_identities: int, images_per_identity: int) -> dict[str, int]:
    """Closed forms used in the protocol docs and tests."""

    if n_identities < 1 or images_per_identity < 1:
        raise ValueError("counts require positive integers")
    per = images_per_identity
    genuine = n_identities * per * (per - 1) // 2
    impostor = (n_identities * (n_identities - 1) // 2) * per * per
    return {"genuine": genuine, "impostor": impostor}
