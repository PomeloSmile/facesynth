"""KC-1: FAR-constrained threshold selection, gray zone, and cluster bootstrap.

The calibration stage only sees calibration-split scores. The test stage must
receive the frozen calibration object and has no API here to tune thresholds on
test data.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

DEFAULT_DELTA_CANDIDATES: tuple[float, ...] = (0.0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08)


class CalibrationError(ValueError):
    """Raised when calibration or bootstrap inputs are invalid."""


def _finite_scores(scores: Iterable[float], name: str) -> list[float]:
    values: list[float] = []
    for raw in scores:
        value = float(raw)
        if not math.isfinite(value):
            raise CalibrationError(f"{name} contains a non-finite value: {raw!r}")
        values.append(value)
    if not values:
        raise CalibrationError(f"{name} must not be empty")
    return values


@dataclass(frozen=True)
class ThresholdSelection:
    target_far: float
    threshold: float
    achieved_far: float
    false_accepts: int
    impostor_pairs: int
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "target_far": self.target_far,
            "threshold": self.threshold,
            "achieved_far": self.achieved_far,
            "false_accepts": self.false_accepts,
            "impostor_pairs": self.impostor_pairs,
            "warnings": list(self.warnings),
        }


def select_threshold_by_far(
    impostor_scores: Sequence[float], target_far: float
) -> ThresholdSelection:
    """Pick the smallest observed threshold whose empirical FAR meets the target.

    Accepting iff ``score >= threshold``. We want the smallest threshold subject
    to ``count(impostor >= threshold) / N <= target_far``, which accepts as many
    pairs as the FAR budget allows. If no observed score qualifies (for example
    ``target_far * N < 1`` or too many ties at the maximum), the threshold is
    set just above the maximum impostor score, yielding FAR = 0 with a warning.
    """

    scores = sorted(_finite_scores(impostor_scores, "impostor_scores"), reverse=True)
    target = float(target_far)
    if not 0.0 <= target < 1.0:
        raise CalibrationError(f"target_far must be in [0, 1), got {target_far!r}")

    n_pairs = len(scores)
    allowed = int(math.floor(target * n_pairs + 1e-12))

    groups: list[tuple[float, int]] = []
    index = 0
    while index < n_pairs:
        end = index
        while end + 1 < n_pairs and scores[end + 1] == scores[index]:
            end += 1
        groups.append((scores[index], end + 1))
        index = end + 1

    chosen: tuple[float, int] | None = None
    for value, count_ge in reversed(groups):
        if count_ge <= allowed:
            chosen = (value, count_ge)
            break

    warnings: list[str] = []
    if chosen is None:
        threshold = math.nextafter(scores[0], math.inf)
        false_accepts = 0
        warnings.append(
            "target_far is below the resolution of the calibration set "
            "(or ties at the top score exceed the budget); threshold set above max impostor score"
        )
    else:
        threshold, false_accepts = chosen
        if false_accepts == 0:
            warnings.append("no impostor scores at or above the chosen threshold")

    return ThresholdSelection(
        target_far=target,
        threshold=threshold,
        achieved_far=false_accepts / n_pairs,
        false_accepts=false_accepts,
        impostor_pairs=n_pairs,
        warnings=tuple(warnings),
    )


@dataclass(frozen=True)
class GrayZoneSelection:
    tau: float
    delta: float
    tau_lo: float
    tau_hi: float
    review_rate: float
    auto_far: float
    auto_frr: float
    auto_coverage: float
    constraint_met: bool
    accepted_genuine: int
    rejected_genuine: int
    review_genuine: int
    accepted_impostor: int
    rejected_impostor: int
    review_impostor: int


def _evaluate_delta(
    genuine: Sequence[float], impostor: Sequence[float], tau: float, delta: float
) -> GrayZoneSelection:
    tau_lo = tau - delta
    accepted_genuine = sum(1 for score in genuine if score >= tau)
    review_genuine = sum(1 for score in genuine if tau_lo <= score < tau)
    rejected_genuine = len(genuine) - accepted_genuine - review_genuine

    accepted_impostor = sum(1 for score in impostor if score >= tau)
    review_impostor = sum(1 for score in impostor if tau_lo <= score < tau)
    rejected_impostor = len(impostor) - accepted_impostor - review_impostor

    total = len(genuine) + len(impostor)
    review_rate = (review_genuine + review_impostor) / total if total else 0.0
    auto_genuine = accepted_genuine + rejected_genuine
    auto_impostor = accepted_impostor + rejected_impostor
    auto_frr = rejected_genuine / auto_genuine if auto_genuine else 0.0
    auto_far = accepted_impostor / auto_impostor if auto_impostor else 0.0

    return GrayZoneSelection(
        tau=tau,
        delta=delta,
        tau_lo=tau_lo,
        tau_hi=tau,
        review_rate=review_rate,
        auto_far=auto_far,
        auto_frr=auto_frr,
        auto_coverage=1.0 - review_rate,
        constraint_met=False,
        accepted_genuine=accepted_genuine,
        rejected_genuine=rejected_genuine,
        review_genuine=review_genuine,
        accepted_impostor=accepted_impostor,
        rejected_impostor=rejected_impostor,
        review_impostor=review_impostor,
    )


def select_gray_zone(
    genuine_scores: Sequence[float],
    impostor_scores: Sequence[float],
    tau: float,
    *,
    delta_candidates: Sequence[float] = DEFAULT_DELTA_CANDIDATES,
    max_review_rate: float = 0.10,
) -> GrayZoneSelection:
    """Choose the smallest delta whose review rate stays within the budget.

    Only candidates with ``review_rate <= max_review_rate`` are eligible; among
    them the one with the lowest auto-decided FRR wins (ties go to the smaller
    delta). If none satisfies the budget, the largest delta is returned with
    ``constraint_met=False`` so the caller can surface a warning.

    Auto FAR/FRR exclude review pairs from both numerator and denominator; the
    conservative, threshold-based view (review counted as not accepted) is
    computed separately by the caller.
    """

    genuine = _finite_scores(genuine_scores, "genuine_scores")
    impostor = _finite_scores(impostor_scores, "impostor_scores")
    tau_value = float(tau)
    if not math.isfinite(tau_value):
        raise CalibrationError(f"tau must be finite, got {tau!r}")
    budget = float(max_review_rate)
    if not 0.0 <= budget <= 1.0:
        raise CalibrationError(f"max_review_rate must be in [0, 1], got {max_review_rate!r}")

    deltas: list[float] = []
    for raw in delta_candidates:
        delta = float(raw)
        if not math.isfinite(delta) or delta < 0:
            raise CalibrationError(f"delta candidates must be finite and >= 0, got {raw!r}")
        deltas.append(delta)
    if not deltas:
        raise CalibrationError("delta_candidates must not be empty")

    evaluated = [
        _evaluate_delta(genuine, impostor, tau_value, delta) for delta in sorted(set(deltas))
    ]
    valid = [item for item in evaluated if item.review_rate <= budget + 1e-12]
    if valid:
        chosen = min(valid, key=lambda item: (item.auto_frr, item.delta))
        return replace(chosen, constraint_met=True)
    chosen = max(evaluated, key=lambda item: item.delta)
    return chosen


@dataclass(frozen=True)
class CalibrationResult:
    target_far: float
    tau: float
    tau_hi: float
    tau_lo: float
    delta: float
    achieved_calib_far: float
    achieved_calib_frr: float
    auto_calib_far: float
    auto_calib_frr: float
    review_rate: float
    auto_coverage: float
    constraint_met: bool
    max_review_rate: float
    n_identities: int
    n_genuine_pairs: int
    n_impostor_pairs: int
    bootstrap_seed: int
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "target_far": self.target_far,
            "tau": self.tau,
            "tau_hi": self.tau_hi,
            "tau_lo": self.tau_lo,
            "delta": self.delta,
            "achieved_calib_far": self.achieved_calib_far,
            "achieved_calib_frr": self.achieved_calib_frr,
            "auto_calib_far": self.auto_calib_far,
            "auto_calib_frr": self.auto_calib_frr,
            "review_rate": self.review_rate,
            "auto_coverage": self.auto_coverage,
            "constraint_met": self.constraint_met,
            "max_review_rate": self.max_review_rate,
            "n_identities": self.n_identities,
            "n_genuine_pairs": self.n_genuine_pairs,
            "n_impostor_pairs": self.n_impostor_pairs,
            "bootstrap_seed": self.bootstrap_seed,
            "warnings": list(self.warnings),
        }


def fit_calibrator(
    genuine_scores: Sequence[float],
    impostor_scores: Sequence[float],
    *,
    target_far: float,
    delta_candidates: Sequence[float] = DEFAULT_DELTA_CANDIDATES,
    max_review_rate: float = 0.10,
    bootstrap_seed: int = 20261012,
    n_identities: int = 0,
) -> CalibrationResult:
    """Run the whole calibration stage on calibration-split scores only."""

    genuine = _finite_scores(genuine_scores, "genuine_scores")
    impostor = _finite_scores(impostor_scores, "impostor_scores")
    selection = select_threshold_by_far(impostor, target_far)
    gray = select_gray_zone(
        genuine,
        impostor,
        selection.threshold,
        delta_candidates=delta_candidates,
        max_review_rate=max_review_rate,
    )
    calib_frr = sum(1 for score in genuine if score < selection.threshold) / len(genuine)

    warnings = list(selection.warnings)
    if not gray.constraint_met:
        warnings.append(
            f"max_review_rate={max_review_rate} could not be satisfied; "
            "returned the largest candidate delta"
        )

    return CalibrationResult(
        target_far=selection.target_far,
        tau=selection.threshold,
        tau_hi=gray.tau_hi,
        tau_lo=gray.tau_lo,
        delta=gray.delta,
        achieved_calib_far=selection.achieved_far,
        achieved_calib_frr=calib_frr,
        auto_calib_far=gray.auto_far,
        auto_calib_frr=gray.auto_frr,
        review_rate=gray.review_rate,
        auto_coverage=gray.auto_coverage,
        constraint_met=gray.constraint_met,
        max_review_rate=float(max_review_rate),
        n_identities=int(n_identities),
        n_genuine_pairs=len(genuine),
        n_impostor_pairs=len(impostor),
        bootstrap_seed=int(bootstrap_seed),
        warnings=tuple(warnings),
    )


@dataclass(frozen=True)
class Interval:
    point: float
    low: float
    high: float

    def to_dict(self) -> dict[str, float]:
        return {"point": self.point, "low": self.low, "high": self.high}


@dataclass(frozen=True)
class BootstrapResult:
    threshold: float
    far: Interval
    frr: Interval
    n_boot: int
    seed: int
    n_identities: int
    alpha: float

    def to_dict(self) -> dict[str, object]:
        return {
            "threshold": self.threshold,
            "far": self.far.to_dict(),
            "frr": self.frr.to_dict(),
            "n_boot": self.n_boot,
            "seed": self.seed,
            "n_identities": self.n_identities,
            "alpha": self.alpha,
            "resampling_unit": "identity",
        }


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    if not sorted_values:
        raise CalibrationError("cannot take percentile of empty samples")
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = q * (len(sorted_values) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def cluster_bootstrap(
    genuine_records: Sequence[tuple[str, float]],
    impostor_records: Sequence[tuple[str, str, float]],
    threshold: float,
    *,
    n_boot: int = 1000,
    seed: int = 20261012,
    alpha: float = 0.05,
) -> BootstrapResult:
    """Identity-cluster bootstrap for FAR/FRR at a frozen threshold.

    ``genuine_records``: ``(identity, score)`` for each same-identity pair.
    ``impostor_records``: ``(identity_a, identity_b, score)`` for each
    different-identity pair. Each replicate resamples identities with
    replacement; an impostor pair's weight is ``count(a) * count(b)`` and a
    genuine pair's weight is ``count(identity)``. The threshold is never
    re-tuned inside the bootstrap.
    """

    tau = float(threshold)
    if not math.isfinite(tau):
        raise CalibrationError(f"threshold must be finite, got {threshold!r}")
    if int(n_boot) < 1:
        raise CalibrationError("n_boot must be >= 1")
    level = float(alpha)
    if not 0.0 < level < 1.0:
        raise CalibrationError(f"alpha must be in (0, 1), got {alpha!r}")

    gen_stats: dict[str, list[int]] = {}
    for record in genuine_records:
        if len(record) != 2:
            raise CalibrationError("genuine records must be (identity, score)")
        label, raw_score = record
        if not isinstance(label, str) or not label.strip():
            raise CalibrationError("identity labels must be non-empty strings")
        score = float(raw_score)
        if not math.isfinite(score):
            raise CalibrationError(f"non-finite score: {raw_score!r}")
        stat = gen_stats.setdefault(label, [0, 0])
        stat[0] += 1
        stat[1] += int(score < tau)

    imp_stats: dict[tuple[str, str], list[int]] = {}
    for record in impostor_records:
        if len(record) != 3:
            raise CalibrationError("impostor records must be (identity_a, identity_b, score)")
        label_a, label_b, raw_score = record
        if not isinstance(label_a, str) or not isinstance(label_b, str):
            raise CalibrationError("identity labels must be strings")
        if not label_a.strip() or not label_b.strip():
            raise CalibrationError("identity labels must be non-empty strings")
        if label_a == label_b:
            raise CalibrationError("impostor record must involve two different identities")
        score = float(raw_score)
        if not math.isfinite(score):
            raise CalibrationError(f"non-finite score: {raw_score!r}")
        key = (label_a, label_b) if label_a < label_b else (label_b, label_a)
        stat = imp_stats.setdefault(key, [0, 0])
        stat[0] += 1
        stat[1] += int(score >= tau)

    if not gen_stats or not imp_stats:
        raise CalibrationError("bootstrap needs both genuine and impostor records")

    identities = sorted(set(gen_stats) | {label for pair in imp_stats for label in pair})
    gen_total = sum(stat[0] for stat in gen_stats.values())
    gen_reject = sum(stat[1] for stat in gen_stats.values())
    imp_total = sum(stat[0] for stat in imp_stats.values())
    imp_accept = sum(stat[1] for stat in imp_stats.values())
    far_point = imp_accept / imp_total
    frr_point = gen_reject / gen_total

    gen_items = list(gen_stats.items())
    imp_items = list(imp_stats.items())
    rng = random.Random(int(seed))
    far_samples: list[float] = []
    frr_samples: list[float] = []
    for _ in range(int(n_boot)):
        counts = Counter(rng.choices(identities, k=len(identities)))
        sample_gen_total = 0
        sample_gen_reject = 0
        for label, (total, rejected) in gen_items:
            weight = counts.get(label, 0)
            sample_gen_total += total * weight
            sample_gen_reject += rejected * weight
        sample_imp_total = 0
        sample_imp_accept = 0
        for (label_a, label_b), (total, accepted) in imp_items:
            weight = counts.get(label_a, 0) * counts.get(label_b, 0)
            sample_imp_total += total * weight
            sample_imp_accept += accepted * weight
        far_samples.append(sample_imp_accept / sample_imp_total if sample_imp_total else 0.0)
        frr_samples.append(sample_gen_reject / sample_gen_total if sample_gen_total else 0.0)

    low_q = level / 2.0
    high_q = 1.0 - level / 2.0
    far_sorted = sorted(far_samples)
    frr_sorted = sorted(frr_samples)
    return BootstrapResult(
        threshold=tau,
        far=Interval(
            point=far_point,
            low=_percentile(far_sorted, low_q),
            high=_percentile(far_sorted, high_q),
        ),
        frr=Interval(
            point=frr_point,
            low=_percentile(frr_sorted, low_q),
            high=_percentile(frr_sorted, high_q),
        ),
        n_boot=int(n_boot),
        seed=int(seed),
        n_identities=len(identities),
        alpha=level,
    )
