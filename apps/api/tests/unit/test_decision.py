import pytest
from facesynth.domain.decision import Decision, decide_identify, decide_verify


def test_verify_three_states_and_boundaries():
    tau, delta = 0.6, 0.02
    assert decide_verify(0.9, tau, delta).decision is Decision.ACCEPT
    assert decide_verify(0.6, tau, delta).decision is Decision.ACCEPT
    assert decide_verify(0.599, tau, delta).decision is Decision.REVIEW
    assert decide_verify(0.58, tau, delta).decision is Decision.REVIEW
    assert decide_verify(0.5799, tau, delta).decision is Decision.REJECT
    assert decide_verify(0.2, tau, delta).reason_codes == ("SCORE_LT_TAU_LO",)


def test_zero_delta_has_no_gray_zone():
    assert decide_verify(0.5999, 0.6, 0.0).decision is Decision.REJECT
    assert decide_verify(0.6, 0.6, 0.0).decision is Decision.ACCEPT


def test_hard_failure_wins_over_everything():
    result = decide_verify(0.99, 0.6, 0.02, hard_fail=True, quality_flags=["BLUR"])
    assert result.decision is Decision.REJECT_HARD
    assert result.reason_codes == ("HARD_FAIL", "BLUR")


def test_soft_quality_flag_blocks_auto_accept_but_not_auto_reject():
    blocked = decide_verify(0.9, 0.6, 0.02, quality_flags=["BLUR"])
    assert blocked.decision is Decision.REVIEW
    assert blocked.reason_codes == ("QUALITY_BLOCKED_AUTO_ACCEPT", "BLUR")
    rejected = decide_verify(0.1, 0.6, 0.02, quality_flags=["BLUR"])
    assert rejected.decision is Decision.REJECT
    allowed = decide_verify(
        0.9, 0.6, 0.02, quality_flags=["BLUR"], quality_blocks_auto_accept=False
    )
    assert allowed.decision is Decision.ACCEPT


def test_flags_are_deduplicated_and_preserve_order():
    result = decide_verify(0.9, 0.6, 0.02, quality_flags=["BLUR", "POSE", "BLUR"])
    assert result.reason_codes == ("QUALITY_BLOCKED_AUTO_ACCEPT", "BLUR", "POSE")


def test_verify_rejects_invalid_inputs():
    with pytest.raises(ValueError, match="score"):
        decide_verify(float("nan"), 0.6, 0.02)
    with pytest.raises(ValueError, match="delta"):
        decide_verify(0.5, 0.6, -0.1)
    with pytest.raises(ValueError, match="tau"):
        decide_verify(0.5, float("inf"), 0.1)


def test_identify_identified_when_top1_and_margin_pass():
    scores = [("A", 0.80), ("B", 0.62), ("C", 0.30)]
    result = decide_identify(scores, tau=0.6, delta=0.02, margin=0.05)
    assert result.decision is Decision.IDENTIFIED
    assert result.label == "A"
    assert result.top1 == pytest.approx(0.8)
    assert result.gap == pytest.approx(0.18)
    assert [label for label, _ in result.candidates] == ["A", "B", "C"]


def test_identify_margin_failure_goes_to_review():
    scores = [("A", 0.80), ("B", 0.78)]
    result = decide_identify(scores, tau=0.6, delta=0.02, margin=0.05)
    assert result.decision is Decision.REVIEW
    assert result.label is None
    assert result.reason_codes == ("MARGIN_TOO_SMALL",)


def test_identify_gray_zone_and_unknown():
    gray = decide_identify([("A", 0.59)], tau=0.6, delta=0.02, margin=0.05)
    assert gray.decision is Decision.REVIEW
    assert gray.reason_codes == ("GRAY_ZONE",)
    unknown = decide_identify([("A", 0.50)], tau=0.6, delta=0.02, margin=0.05)
    assert unknown.decision is Decision.UNKNOWN
    assert unknown.reason_codes == ("BELOW_TAU_LO",)


def test_identify_single_candidate_gap_is_infinite():
    result = decide_identify([("A", 0.8)], tau=0.6, delta=0.02, margin=0.05)
    assert result.decision is Decision.IDENTIFIED
    assert result.top2 is None
    assert result.gap == float("inf")


def test_identify_empty_tie_quality_and_hard_fail():
    empty = decide_identify([], tau=0.6, delta=0.02, margin=0.05)
    assert empty.decision is Decision.UNKNOWN
    assert empty.reason_codes == ("NO_CANDIDATES",)

    tied = decide_identify([("B", 0.8), ("A", 0.8)], tau=0.6, delta=0.02, margin=0.0)
    assert tied.label == "A"  # deterministic tie-break by label

    quality = decide_identify(
        [("A", 0.9)], tau=0.6, delta=0.02, margin=0.05, quality_flags=["BLUR"]
    )
    assert quality.decision is Decision.REVIEW

    hard = decide_identify([("A", 0.9)], tau=0.6, delta=0.02, margin=0.05, hard_fail=True)
    assert hard.decision is Decision.REJECT_HARD


def test_identify_rejects_duplicate_candidates_and_bad_margin():
    with pytest.raises(ValueError, match="duplicate"):
        decide_identify([("A", 0.8), ("A", 0.7)], 0.6, 0.02, 0.05)
    with pytest.raises(ValueError, match="margin"):
        decide_identify([("A", 0.8)], 0.6, 0.02, -0.01)
