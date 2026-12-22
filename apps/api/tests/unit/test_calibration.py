import inspect
import math

import pytest
from facesynth.domain.calibration import (
    DEFAULT_DELTA_CANDIDATES,
    CalibrationError,
    cluster_bootstrap,
    fit_calibrator,
    select_gray_zone,
    select_threshold_by_far,
)


def test_threshold_is_smallest_value_meeting_far_budget():
    impostor = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2]
    selection = select_threshold_by_far(impostor, target_far=0.25)
    # allowed = floor(0.25 * 8) = 2; smallest observed value with count>=value <= 2 is 0.8
    assert selection.threshold == pytest.approx(0.8)
    assert selection.false_accepts == 2
    assert selection.achieved_far == pytest.approx(0.25)
    assert selection.warnings == ()


def test_threshold_moves_up_when_target_far_gets_stricter():
    impostor = [index / 100 for index in range(1, 101)]
    loose = select_threshold_by_far(impostor, target_far=0.10)
    strict = select_threshold_by_far(impostor, target_far=0.01)
    assert strict.threshold >= loose.threshold
    assert strict.achieved_far <= 0.01 + 1e-12
    assert loose.achieved_far <= 0.10 + 1e-12


def test_ties_at_top_fall_back_above_max_with_warning():
    impostor = [0.9, 0.9, 0.9, 0.5, 0.4, 0.3, 0.2, 0.1]
    selection = select_threshold_by_far(impostor, target_far=0.25)
    assert selection.threshold > 0.9
    assert selection.false_accepts == 0
    assert selection.achieved_far == 0.0
    assert any("ties" in warning for warning in selection.warnings)


def test_target_far_zero_sets_threshold_above_max():
    selection = select_threshold_by_far([0.9, 0.4, 0.2], target_far=0.0)
    assert selection.threshold > 0.9
    assert selection.achieved_far == 0.0
    assert selection.false_accepts == 0


@pytest.mark.parametrize("target", [-0.1, 1.0, 1.5, math.nan])
def test_invalid_target_far_raises(target):
    with pytest.raises(CalibrationError, match="target_far"):
        select_threshold_by_far([0.5, 0.4], target_far=target)


def test_empty_or_non_finite_scores_raise():
    with pytest.raises(CalibrationError, match="must not be empty"):
        select_threshold_by_far([], target_far=0.1)
    with pytest.raises(CalibrationError, match="non-finite"):
        select_threshold_by_far([0.5, math.inf], target_far=0.1)


def test_gray_zone_prefers_candidate_within_review_budget():
    genuine = [0.95, 0.90, 0.45, 0.42, 0.30]
    impostor = [0.20, 0.15, 0.10, 0.05]
    result = select_gray_zone(
        genuine,
        impostor,
        tau=0.5,
        delta_candidates=[0.0, 0.1],
        max_review_rate=0.30,
    )
    assert result.constraint_met is True
    assert result.delta == pytest.approx(0.1)
    assert result.tau_lo == pytest.approx(0.4)
    assert result.review_genuine == 2
    assert result.review_impostor == 0
    assert result.rejected_genuine == 1
    assert result.auto_frr == pytest.approx(1 / 3)
    assert result.review_rate == pytest.approx(2 / 9)
    assert result.auto_coverage == pytest.approx(7 / 9)


def test_gray_zone_constraint_failure_is_flagged():
    result = select_gray_zone(
        [0.9, 0.45],
        [0.1, 0.05],
        tau=0.5,
        delta_candidates=[0.2],
        max_review_rate=0.0,
    )
    assert result.constraint_met is False
    assert result.delta == pytest.approx(0.2)


def test_zero_delta_means_no_gray_zone():
    result = select_gray_zone([0.9, 0.4], [0.1], tau=0.5, delta_candidates=[0.0])
    assert result.review_rate == 0.0
    assert result.auto_frr == pytest.approx(0.5)
    assert result.auto_far == 0.0


def test_fit_calibrator_uses_calibration_only_api():
    params = inspect.signature(fit_calibrator).parameters
    assert "genuine_scores" in params and "impostor_scores" in params
    assert not any("test" in name for name in params)
    assert DEFAULT_DELTA_CANDIDATES[0] == 0.0


def test_fit_calibrator_outputs_frozen_thresholds_and_warnings():
    genuine = [0.9, 0.85, 0.55, 0.45, 0.4, 0.2]
    impostor = [index / 100 for index in range(1, 101)]
    result = fit_calibrator(
        genuine,
        impostor,
        target_far=0.02,
        delta_candidates=[0.0, 0.05],
        max_review_rate=0.2,
        bootstrap_seed=99,
        n_identities=5,
    )
    assert result.target_far == pytest.approx(0.02)
    assert result.achieved_calib_far <= 0.02 + 1e-12
    assert result.tau_hi == result.tau
    assert result.tau_lo == pytest.approx(result.tau - result.delta)
    assert result.n_identities == 5
    assert result.n_genuine_pairs == len(genuine)
    assert result.n_impostor_pairs == len(impostor)
    payload = result.to_dict()
    assert payload["tau"] == result.tau
    assert payload["bootstrap_seed"] == 99


def test_bootstrap_point_estimates_match_hand_counts_and_reproduce():
    genuine_records = [("A", 0.9), ("A", 0.4), ("B", 0.8), ("B", 0.7)]
    impostor_records = [("A", "B", 0.3), ("A", "B", 0.85), ("B", "C", 0.2), ("A", "C", 0.6)]
    first = cluster_bootstrap(genuine_records, impostor_records, threshold=0.6, n_boot=80, seed=7)
    second = cluster_bootstrap(genuine_records, impostor_records, threshold=0.6, n_boot=80, seed=7)
    assert first == second
    # genuine: A has one reject of two; B none -> 1/4
    assert first.frr.point == pytest.approx(0.25)
    # impostor: accepted iff >= 0.6 -> 0.85 and 0.6 accepted -> 2/4
    assert first.far.point == pytest.approx(0.5)
    assert first.n_identities == 3
    assert first.n_boot == 80
    assert 0.0 <= first.far.low <= first.far.high <= 1.0
    assert 0.0 <= first.frr.low <= first.frr.high <= 1.0
    payload = first.to_dict()
    assert payload["resampling_unit"] == "identity"
    assert payload["threshold"] == pytest.approx(0.6)


def test_bootstrap_is_identity_cluster_resampling_not_pair_level():
    # Identity A has many identical pairs; resampling identities can drop/duplicate
    # all of A at once, so the CI must not collapse to zero width.
    genuine_records = [("A", 0.9)] * 30 + [("B", 0.85)] * 30 + [("C", 0.2)] * 30
    impostor_records = [("A", "B", 0.1)] * 30 + [("A", "C", 0.3)] * 30 + [("B", "C", 0.2)] * 30
    result = cluster_bootstrap(
        genuine_records, impostor_records, threshold=0.5, n_boot=200, seed=11
    )
    assert result.frr.point == pytest.approx(1 / 3)
    assert result.far.point == 0.0
    assert result.frr.high > result.frr.low


def test_bootstrap_rejects_bad_inputs():
    with pytest.raises(CalibrationError, match="different identities"):
        cluster_bootstrap([("A", 0.9)], [("A", "A", 0.1)], 0.5)
    with pytest.raises(CalibrationError, match="must be >= 1"):
        cluster_bootstrap([("A", 0.9)], [("A", "B", 0.1)], 0.5, n_boot=0)
    with pytest.raises(CalibrationError, match="alpha"):
        cluster_bootstrap([("A", 0.9)], [("A", "B", 0.1)], 0.5, alpha=1.0)
    with pytest.raises(CalibrationError, match="both genuine and impostor"):
        cluster_bootstrap([("A", 0.9)], [], 0.5)
