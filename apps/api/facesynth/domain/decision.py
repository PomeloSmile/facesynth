"""Verification and identification decision rules (KS-1 decision layer)."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum


class Decision(StrEnum):
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    REVIEW = "REVIEW"
    REJECT_HARD = "REJECT_HARD"
    IDENTIFIED = "IDENTIFIED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class VerifyDecision:
    decision: Decision
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"decision": self.decision.value, "reason_codes": list(self.reason_codes)}


@dataclass(frozen=True)
class IdentifyDecision:
    decision: Decision
    label: str | None
    top1: float | None
    top2: float | None
    gap: float | None
    candidates: tuple[tuple[str, float], ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "decision": self.decision.value,
            "label": self.label,
            "top1": self.top1,
            "top2": self.top2,
            "gap": self.gap,
            "candidates": [{"label": label, "score": score} for label, score in self.candidates],
            "reason_codes": list(self.reason_codes),
        }


def _validate_scales(tau: float, delta: float) -> tuple[float, float]:
    tau_value = float(tau)
    delta_value = float(delta)
    if not math.isfinite(tau_value):
        raise ValueError(f"tau must be finite, got {tau!r}")
    if not math.isfinite(delta_value) or delta_value < 0.0:
        raise ValueError(f"delta must be finite and >= 0, got {delta!r}")
    return tau_value, delta_value


def _clean_flags(quality_flags: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(str(flag) for flag in quality_flags))


def decide_verify(
    score: float,
    tau: float,
    delta: float,
    *,
    quality_flags: Iterable[str] = (),
    hard_fail: bool = False,
    quality_blocks_auto_accept: bool = True,
) -> VerifyDecision:
    """Three-state 1:1 decision with gray zone and soft quality flags.

    - hard failure (no face, too small, alignment failed) -> REJECT_HARD
    - score >= tau -> ACCEPT, unless soft quality flags block auto-accept (REVIEW)
    - score < tau - delta -> REJECT
    - otherwise -> REVIEW (gray zone)

    Soft quality flags never force an automatic rejection by themselves.
    """

    value = float(score)
    if not math.isfinite(value):
        raise ValueError(f"score must be finite, got {score!r}")
    tau_value, delta_value = _validate_scales(tau, delta)
    flags = _clean_flags(quality_flags)

    if hard_fail:
        return VerifyDecision(Decision.REJECT_HARD, ("HARD_FAIL", *flags))
    if value >= tau_value:
        if quality_blocks_auto_accept and flags:
            return VerifyDecision(Decision.REVIEW, ("QUALITY_BLOCKED_AUTO_ACCEPT", *flags))
        return VerifyDecision(Decision.ACCEPT, ("SCORE_GE_TAU",))
    if value < tau_value - delta_value:
        return VerifyDecision(Decision.REJECT, ("SCORE_LT_TAU_LO",))
    return VerifyDecision(Decision.REVIEW, ("GRAY_ZONE",))


def decide_identify(
    scores: Iterable[tuple[str, float]],
    tau: float,
    delta: float,
    margin: float,
    *,
    quality_flags: Iterable[str] = (),
    hard_fail: bool = False,
    quality_blocks_auto_accept: bool = True,
    top_k: int = 5,
) -> IdentifyDecision:
    """Open-set 1:N decision: top1 threshold + top1-top2 margin."""

    tau_value, delta_value = _validate_scales(tau, delta)
    margin_value = float(margin)
    if not math.isfinite(margin_value) or margin_value < 0.0:
        raise ValueError(f"margin must be finite and >= 0, got {margin!r}")
    if int(top_k) < 1:
        raise ValueError("top_k must be >= 1")

    parsed: list[tuple[str, float]] = []
    seen: set[str] = set()
    for item in scores:
        if len(item) != 2:
            raise ValueError("scores items must be (label, score)")
        label, raw_score = item
        if not isinstance(label, str) or not label.strip():
            raise ValueError("candidate label must be a non-empty string")
        if label in seen:
            raise ValueError(f"duplicate candidate label: {label}")
        seen.add(label)
        value = float(raw_score)
        if not math.isfinite(value):
            raise ValueError(f"non-finite score for {label}: {raw_score!r}")
        parsed.append((label, value))

    flags = _clean_flags(quality_flags)
    ranked = tuple(sorted(parsed, key=lambda item: (-item[1], item[0]))[: int(top_k)])
    if not ranked:
        return IdentifyDecision(
            decision=Decision.UNKNOWN,
            label=None,
            top1=None,
            top2=None,
            gap=None,
            candidates=(),
            reason_codes=("NO_CANDIDATES",),
        )
    top1_label, top1 = ranked[0]
    top2 = ranked[1][1] if len(ranked) >= 2 else None
    gap = top1 - top2 if top2 is not None else math.inf

    if hard_fail:
        return IdentifyDecision(
            decision=Decision.REJECT_HARD,
            label=None,
            top1=top1,
            top2=top2,
            gap=gap,
            candidates=ranked,
            reason_codes=("HARD_FAIL", *flags),
        )
    if top1 >= tau_value and gap >= margin_value:
        if quality_blocks_auto_accept and flags:
            return IdentifyDecision(
                decision=Decision.REVIEW,
                label=None,
                top1=top1,
                top2=top2,
                gap=gap,
                candidates=ranked,
                reason_codes=("QUALITY_BLOCKED_AUTO_ACCEPT", *flags),
            )
        return IdentifyDecision(
            decision=Decision.IDENTIFIED,
            label=top1_label,
            top1=top1,
            top2=top2,
            gap=gap,
            candidates=ranked,
            reason_codes=("TOP1_GE_TAU_AND_MARGIN_OK",),
        )
    if top1 >= tau_value - delta_value:
        reason = "MARGIN_TOO_SMALL" if top1 >= tau_value else "GRAY_ZONE"
        return IdentifyDecision(
            decision=Decision.REVIEW,
            label=None,
            top1=top1,
            top2=top2,
            gap=gap,
            candidates=ranked,
            reason_codes=(reason,),
        )
    return IdentifyDecision(
        decision=Decision.UNKNOWN,
        label=None,
        top1=top1,
        top2=top2,
        gap=gap,
        candidates=ranked,
        reason_codes=("BELOW_TAU_LO",),
    )
