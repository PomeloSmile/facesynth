"""Score-based verification metrics.

All functions take "higher score = more similar" arrays: genuine scores come
from same-identity pairs and impostor scores from different-identity pairs.
Thresholds use the convention ``accept iff score >= threshold``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


def _as_finite(scores: Sequence[float], name: str) -> list[float]:
    values: list[float] = []
    for raw in scores:
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError(f"{name} contains a non-finite score: {raw!r}")
        values.append(value)
    return values


def _require_both(
    genuine_scores: Sequence[float], impostor_scores: Sequence[float]
) -> tuple[list[float], list[float]]:
    genuine = _as_finite(genuine_scores, "genuine_scores")
    impostor = _as_finite(impostor_scores, "impostor_scores")
    if not genuine or not impostor:
        raise ValueError("both genuine_scores and impostor_scores must be non-empty")
    return genuine, impostor


@dataclass(frozen=True)
class ConfusionCounts:
    """Counts at one threshold; review pairs are treated as not accepted."""

    tp: int
    fn: int
    tn: int
    fp: int

    @property
    def total(self) -> int:
        return self.tp + self.fn + self.tn + self.fp

    def far(self) -> float:
        denom = self.fp + self.tn
        return self.fp / denom if denom else 0.0

    def frr(self) -> float:
        denom = self.tp + self.fn
        return self.fn / denom if denom else 0.0

    def accuracy(self) -> float:
        return (self.tp + self.tn) / self.total if self.total else 0.0


@dataclass(frozen=True)
class TarAtFar:
    target_far: float
    tar: float
    far: float
    threshold: float

    def to_dict(self) -> dict[str, float]:
        return {
            "target_far": self.target_far,
            "tar": self.tar,
            "far": self.far,
            "threshold": self.threshold,
        }


def confusion_at_threshold(
    genuine_scores: Sequence[float], impostor_scores: Sequence[float], threshold: float
) -> ConfusionCounts:
    genuine, impostor = _require_both(genuine_scores, impostor_scores)
    tau = float(threshold)
    if not math.isfinite(tau):
        raise ValueError(f"threshold must be finite, got {threshold!r}")
    tp = sum(1 for score in genuine if score >= tau)
    fp = sum(1 for score in impostor if score >= tau)
    return ConfusionCounts(tp=tp, fn=len(genuine) - tp, tn=len(impostor) - fp, fp=fp)


def far_frr_at_threshold(
    genuine_scores: Sequence[float], impostor_scores: Sequence[float], threshold: float
) -> tuple[float, float]:
    counts = confusion_at_threshold(genuine_scores, impostor_scores, threshold)
    return counts.far(), counts.frr()


def accuracy_at_threshold(
    genuine_scores: Sequence[float], impostor_scores: Sequence[float], threshold: float
) -> float:
    return confusion_at_threshold(genuine_scores, impostor_scores, threshold).accuracy()


def tar_at_far(
    genuine_scores: Sequence[float], impostor_scores: Sequence[float], target_far: float
) -> TarAtFar:
    """Best TAR achievable with empirical FAR <= target_far.

    Uses observed scores as candidate thresholds, plus one threshold strictly
    above the maximum score so the all-reject point (FAR=0, TAR=0) is covered.
    Ties are handled by counting ``score >= threshold``.
    """

    genuine, impostor = _require_both(genuine_scores, impostor_scores)
    target = float(target_far)
    if not 0.0 <= target <= 1.0:
        raise ValueError(f"target_far must be in [0, 1], got {target_far!r}")

    all_scores = genuine + impostor
    candidates = sorted(set(all_scores), reverse=True)
    candidates.append(math.nextafter(max(all_scores), math.inf))

    best_tar = -1.0
    best_far = 1.0
    best_tau = candidates[0]
    n_genuine = len(genuine)
    for tau in candidates:
        tp = sum(1 for score in genuine if score >= tau)
        fp = sum(1 for score in impostor if score >= tau)
        far = fp / len(impostor)
        tar = tp / n_genuine
        if far <= target + 1e-12 and (
            tar > best_tar + 1e-12 or (abs(tar - best_tar) <= 1e-12 and far < best_far - 1e-12)
        ):
            best_tar, best_far, best_tau = tar, far, tau
    return TarAtFar(target_far=target, tar=best_tar, far=best_far, threshold=best_tau)


def roc_auc(genuine_scores: Sequence[float], impostor_scores: Sequence[float]) -> float:
    """Rank-based ROC AUC with average ranks for ties."""

    genuine, impostor = _require_both(genuine_scores, impostor_scores)
    labelled = [(score, 1) for score in genuine] + [(score, 0) for score in impostor]
    labelled.sort(key=lambda item: item[0])

    rank_sum = 0.0
    rank = 1
    index = 0
    total = len(labelled)
    while index < total:
        end = index
        while end + 1 < total and labelled[end + 1][0] == labelled[index][0]:
            end += 1
        group_size = end - index + 1
        average_rank = rank + (group_size - 1) / 2.0
        positives = sum(1 for position in range(index, end + 1) if labelled[position][1] == 1)
        rank_sum += average_rank * positives
        rank += group_size
        index = end + 1

    n_pos = len(genuine)
    n_neg = len(impostor)
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def roc_points(
    genuine_scores: Sequence[float], impostor_scores: Sequence[float]
) -> list[tuple[float, float, float, float]]:
    """Return ``(threshold, far, frr, tar)`` points ordered by threshold descending."""

    genuine, impostor = _require_both(genuine_scores, impostor_scores)
    points: list[tuple[float, float, float, float]] = []
    for tau in sorted(set(genuine + impostor), reverse=True):
        counts = confusion_at_threshold(genuine, impostor, tau)
        points.append((tau, counts.far(), counts.frr(), counts.tp / len(genuine)))
    return points


def equal_error_rate(genuine_scores: Sequence[float], impostor_scores: Sequence[float]) -> float:
    """Approximate EER: FAR and FRR averaged at the point of closest approach.

    The all-reject and all-accept corners are included so that well-separated
    data can reach EER = 0.
    """

    genuine, impostor = _require_both(genuine_scores, impostor_scores)
    all_scores = genuine + impostor
    corners = [
        (math.nextafter(max(all_scores), math.inf), 0.0, 1.0, 0.0),
        (math.nextafter(min(all_scores), -math.inf), 1.0, 0.0, 1.0),
    ]
    points = corners[:1] + roc_points(genuine, impostor) + corners[1:]
    best = min(points, key=lambda point: abs(point[1] - point[2]))
    return (best[1] + best[2]) / 2.0


def rank_k_accuracy(
    ranked_predictions: Sequence[Sequence[str]], true_labels: Sequence[str], k: int = 1
) -> float:
    """Closed-set identification accuracy: true label appears in top-k."""

    if len(ranked_predictions) != len(true_labels):
        raise ValueError("ranked_predictions and true_labels must have the same length")
    if k < 1:
        raise ValueError("k must be >= 1")
    if not true_labels:
        raise ValueError("true_labels must not be empty")
    hits = sum(
        1
        for ranking, truth in zip(ranked_predictions, true_labels, strict=True)
        if truth in list(ranking)[:k]
    )
    return hits / len(true_labels)
