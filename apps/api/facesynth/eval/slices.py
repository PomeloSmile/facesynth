"""Ethnicity-aware slices for verification results.

Metrics are always computed with the frozen threshold ``tau`` from calibration;
nothing here re-fits a threshold on test data. Slices answer two questions:

1. how does the system behave on Asian faces vs non-Asian faces (same-identity
   and same-ethnicity impostor pairs), and
2. how do cross-ethnicity impostor pairs score ("other-race effect" check).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from ..domain.metrics import roc_auc, tar_at_far

GENUINE_ASIAN = "genuine_asian"
GENUINE_NON_ASIAN = "genuine_non_asian"
GENUINE_UNSPECIFIED = "genuine_unspecified"
IMPOSTOR_WITHIN_ASIAN = "impostor_within_asian"
IMPOSTOR_WITHIN_NON_ASIAN = "impostor_within_non_asian"
IMPOSTOR_CROSS = "impostor_cross_asian_non_asian"
IMPOSTOR_WITH_UNSPECIFIED = "impostor_with_unspecified"

ASIAN_VALUES = frozenset({"asian", "east_asian", "southeast_asian", "indian", "south_asian"})


def is_asian(ethnicity: str | None) -> bool:
    value = (ethnicity or "").strip().lower().replace(" ", "_").replace("-", "_")
    return value in ASIAN_VALUES


def pair_slice(*, same_identity: bool, ethnicity_a: str | None, ethnicity_b: str | None) -> str:
    a_known = bool(ethnicity_a) and ethnicity_a != "unspecified"
    b_known = bool(ethnicity_b) and ethnicity_b != "unspecified"
    a_asian = is_asian(ethnicity_a)
    b_asian = is_asian(ethnicity_b)
    if same_identity:
        if not a_known:
            return GENUINE_UNSPECIFIED
        return GENUINE_ASIAN if a_asian else GENUINE_NON_ASIAN
    if not (a_known and b_known):
        return IMPOSTOR_WITH_UNSPECIFIED
    if a_asian and b_asian:
        return IMPOSTOR_WITHIN_ASIAN
    if not a_asian and not b_asian:
        return IMPOSTOR_WITHIN_NON_ASIAN
    return IMPOSTOR_CROSS


def _mean(scores: Sequence[float]) -> float | None:
    if not scores:
        return None
    return sum(scores) / len(scores)


def _class_rates(rows: Sequence[Mapping[str, Any]], tau: float, genuine: bool) -> dict[str, Any]:
    total = len(rows)
    if total == 0:
        return {"n_pairs": 0}
    scores = [float(row["score"]) for row in rows]
    accepted = sum(1 for score in scores if score >= tau)
    review = sum(1 for row in rows if row.get("decision") == "REVIEW")
    if genuine:
        rejected = total - accepted - review
        auto = accepted + rejected
        return {
            "n_pairs": total,
            "frr_at_tau": (total - accepted) / total,
            "auto_frr": rejected / auto if auto else 0.0,
            "review_rate": review / total,
            "mean_score": _mean(scores),
            "min_score": min(scores),
        }
    rejected = total - accepted - review
    auto = accepted + rejected
    return {
        "n_pairs": total,
        "far_at_tau": accepted / total,
        "auto_far": accepted / auto if auto else 0.0,
        "review_rate": review / total,
        "mean_score": _mean(scores),
        "max_score": max(scores),
    }


def _combined(
    genuine_rows: Sequence[Mapping[str, Any]],
    impostor_rows: Sequence[Mapping[str, Any]],
    tau: float,
) -> dict[str, Any]:
    result: dict[str, Any] = {"threshold": tau}
    result["genuine"] = _class_rates(genuine_rows, tau, genuine=True)
    result["impostor"] = _class_rates(impostor_rows, tau, genuine=False)
    genuine_scores = [float(row["score"]) for row in genuine_rows]
    impostor_scores = [float(row["score"]) for row in impostor_rows]
    if result["genuine"]["n_pairs"] and result["impostor"]["n_pairs"]:
        if len(genuine_scores) >= 1 and len(impostor_scores) >= 1:
            result["auc"] = roc_auc(genuine_scores, impostor_scores)
            result["tar_at_far_1pct"] = tar_at_far(genuine_scores, impostor_scores, 0.01).to_dict()
    return result


def summarize_slices(rows: Sequence[Mapping[str, Any]], tau: float) -> dict[str, Any]:
    """Group pair rows by slice and compute frozen-threshold metrics.

    ``rows`` must contain ``same_identity``, ``score``, ``decision`` and
    ``slice`` (or ``identity_a``/``identity_b`` with an ``ethnicity`` map is
    required to derive it).
    """

    if not math.isfinite(float(tau)):
        raise ValueError(f"tau must be finite, got {tau!r}")
    tau_value = float(tau)
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["slice"]), []).append(row)

    def rows_for(key: str) -> list[Mapping[str, Any]]:
        return grouped.get(key, [])

    all_genuine = [row for row in rows if bool(row["same_identity"])]
    all_impostor = [row for row in rows if not bool(row["same_identity"])]

    asian_genuine = rows_for(GENUINE_ASIAN)
    asian_impostor = rows_for(IMPOSTOR_WITHIN_ASIAN)
    non_asian_genuine = rows_for(GENUINE_NON_ASIAN)
    non_asian_impostor = rows_for(IMPOSTOR_WITHIN_NON_ASIAN)

    return {
        "threshold": tau_value,
        "note": (
            "All slices use the threshold frozen from the calibration split; no threshold "
            "is re-fitted per slice."
        ),
        "all": _combined(all_genuine, all_impostor, tau_value),
        "asian": _combined(asian_genuine, asian_impostor, tau_value),
        "non_asian": _combined(non_asian_genuine, non_asian_impostor, tau_value),
        "cross_ethnicity_impostor": _class_rates(rows_for(IMPOSTOR_CROSS), tau_value, False),
        "unspecified": _combined(
            rows_for(GENUINE_UNSPECIFIED),
            rows_for(IMPOSTOR_WITH_UNSPECIFIED),
            tau_value,
        ),
        "by_slice": {
            key: _class_rates(value, tau_value, genuine=bool(value[0]["same_identity"]))
            for key, value in sorted(grouped.items())
            if value
        },
    }
