"""Identity-level dataset splits and leakage checks (KC-1).

Every image of one identity must land in exactly one split. Splitting images at
random lets the same person appear in calibration and test, which inflates
metrics. These helpers are pure functions with no framework dependencies.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass


class DatasetSplitError(ValueError):
    """Raised when an identity-level split is invalid or leaks identities."""


@dataclass(frozen=True)
class SplitResult:
    """Immutable result of an identity-level split."""

    calib_ids: tuple[str, ...]
    test_ids: tuple[str, ...]
    seed: int

    def as_dict(self) -> dict[str, list[str]]:
        return {"calib": list(self.calib_ids), "test": list(self.test_ids)}


def _normalize_ids(identities: Iterable[str]) -> list[str]:
    labels: list[str] = []
    for raw in identities:
        if not isinstance(raw, str):
            raise DatasetSplitError(f"identity label must be str, got {type(raw).__name__}")
        label = raw.strip()
        if not label:
            raise DatasetSplitError("identity label must not be empty")
        labels.append(label)
    seen: set[str] = set()
    duplicates: set[str] = set()
    for label in labels:
        if label in seen:
            duplicates.add(label)
        seen.add(label)
    if duplicates:
        raise DatasetSplitError(f"duplicate identity labels: {sorted(duplicates)}")
    return labels


def assert_no_identity_overlap(
    calib_ids: Iterable[str],
    test_ids: Iterable[str],
    unknown_ids: Iterable[str] = (),
) -> None:
    """Raise ``DatasetSplitError`` if any identity appears in more than one split."""

    calib = set(_normalize_ids(calib_ids))
    test = set(_normalize_ids(test_ids))
    unknown = set(_normalize_ids(unknown_ids))
    overlaps: list[str] = []
    for name_a, set_a, name_b, set_b in (
        ("calib", calib, "test", test),
        ("calib", calib, "unknown", unknown),
        ("test", test, "unknown", unknown),
    ):
        shared = sorted(set_a & set_b)
        if shared:
            overlaps.append(f"{name_a}&{name_b}={shared}")
    if overlaps:
        raise DatasetSplitError("identity leakage between splits: " + "; ".join(overlaps))


def split_by_identity(
    identities: Iterable[str],
    *,
    calib_ratio: float = 0.7,
    seed: int = 20261012,
    min_per_split: int = 1,
) -> SplitResult:
    """Split identities into calibration and test groups.

    The split is deterministic for a given ``(identities, calib_ratio, seed)``
    and is made on sorted labels before shuffling, so input order does not
    matter. Labels are returned sorted for stable manifests.
    """

    labels = _normalize_ids(identities)
    if not 0.0 < calib_ratio < 1.0:
        raise DatasetSplitError(f"calib_ratio must be in (0, 1), got {calib_ratio}")
    if min_per_split < 1:
        raise DatasetSplitError("min_per_split must be >= 1")
    if len(labels) < 2 * min_per_split:
        raise DatasetSplitError(
            f"need at least {2 * min_per_split} identities to fill both splits, got {len(labels)}"
        )

    ordered = sorted(labels)
    random.Random(seed).shuffle(ordered)
    n_calib = int(round(len(ordered) * calib_ratio))
    n_calib = max(min_per_split, min(len(ordered) - min_per_split, n_calib))
    result = SplitResult(
        calib_ids=tuple(sorted(ordered[:n_calib])),
        test_ids=tuple(sorted(ordered[n_calib:])),
        seed=seed,
    )
    assert_no_identity_overlap(result.calib_ids, result.test_ids)
    return result
