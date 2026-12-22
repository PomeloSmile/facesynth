import math

import pytest
from facesynth.domain.metrics import (
    ConfusionCounts,
    accuracy_at_threshold,
    confusion_at_threshold,
    equal_error_rate,
    far_frr_at_threshold,
    rank_k_accuracy,
    roc_auc,
    roc_points,
    tar_at_far,
)


def test_confusion_counts_hand_computed():
    genuine = [0.9, 0.8, 0.3]
    impostor = [0.7, 0.2, 0.1, 0.05]
    counts = confusion_at_threshold(genuine, impostor, 0.5)
    assert counts == ConfusionCounts(tp=2, fn=1, tn=3, fp=1)
    assert counts.far() == pytest.approx(0.25)
    assert counts.frr() == pytest.approx(1 / 3)
    assert counts.accuracy() == pytest.approx(5 / 7)
    assert accuracy_at_threshold(genuine, impostor, 0.5) == pytest.approx(5 / 7)
    assert far_frr_at_threshold(genuine, impostor, 0.5) == pytest.approx((0.25, 1 / 3))


def test_threshold_is_inclusive():
    counts = confusion_at_threshold([0.5], [0.5], 0.5)
    assert counts.tp == 1 and counts.fp == 1


def test_auc_perfect_and_chance():
    assert roc_auc([0.9, 0.8], [0.3, 0.1]) == pytest.approx(1.0)
    assert roc_auc([0.5, 0.6], [0.4, 0.7]) == pytest.approx(0.5)
    assert roc_auc([0.5], [0.5]) == pytest.approx(0.5)  # tie counts as half


def test_tar_at_far_hand_computed():
    genuine = [0.9, 0.7, 0.6]
    impostor = [0.8, 0.4, 0.2, 0.1]
    # target 0.25 allows 1 false accept; tau=0.6 gives far=0.25, tar=3/3
    result = tar_at_far(genuine, impostor, 0.25)
    assert result.far == pytest.approx(0.25)
    assert result.tar == pytest.approx(1.0)
    assert result.threshold == pytest.approx(0.6)
    # target 0 accepts only genuine above 0.8: tau=0.9 -> far 0, tar 1/3
    strict = tar_at_far(genuine, impostor, 0.0)
    assert strict.far == pytest.approx(0.0)
    assert strict.tar == pytest.approx(1 / 3)
    assert strict.threshold == pytest.approx(0.9)


def test_eer_simple_cases():
    assert equal_error_rate([0.9, 0.8], [0.3, 0.1]) == pytest.approx(0.0)
    assert equal_error_rate([0.6, 0.8], [0.4, 0.7]) == pytest.approx(0.5)


def test_roc_points_are_ordered_by_threshold_desc():
    points = roc_points([0.9, 0.5], [0.7, 0.2])
    thresholds = [point[0] for point in points]
    assert thresholds == sorted(thresholds, reverse=True)
    assert points[0][1] == 0.0  # far at highest threshold


def test_rank_k_accuracy():
    rankings = [["a", "b", "c"], ["b", "c", "a"], ["c", "a", "b"]]
    truths = ["a", "b", "b"]
    assert rank_k_accuracy(rankings, truths, k=1) == pytest.approx(2 / 3)
    assert rank_k_accuracy(rankings, truths, k=2) == pytest.approx(2 / 3)
    assert rank_k_accuracy(rankings, truths, k=3) == pytest.approx(1.0)


def test_non_finite_and_empty_inputs_raise():
    with pytest.raises(ValueError, match="non-finite"):
        confusion_at_threshold([math.nan], [0.1], 0.5)
    with pytest.raises(ValueError, match="non-empty"):
        confusion_at_threshold([], [0.1], 0.5)
    with pytest.raises(ValueError, match="target_far"):
        tar_at_far([0.5], [0.1], 1.5)
    with pytest.raises(ValueError, match="same length"):
        rank_k_accuracy([["a"]], ["a", "b"])
