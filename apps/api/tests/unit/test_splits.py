import pytest
from facesynth.domain.splits import (
    DatasetSplitError,
    assert_no_identity_overlap,
    split_by_identity,
)


def test_split_is_deterministic_and_order_independent():
    labels = [f"id_{index:03d}" for index in range(100)]
    first = split_by_identity(labels, calib_ratio=0.7, seed=20261012)
    second = split_by_identity(list(reversed(labels)), calib_ratio=0.7, seed=20261012)
    assert first == second
    assert len(first.calib_ids) == 70
    assert len(first.test_ids) == 30
    assert set(first.calib_ids) | set(first.test_ids) == set(labels)
    assert not set(first.calib_ids) & set(first.test_ids)


def test_different_seed_changes_membership():
    labels = [f"id_{index:03d}" for index in range(100)]
    first = split_by_identity(labels, seed=1)
    second = split_by_identity(labels, seed=2)
    assert first.calib_ids != second.calib_ids


def test_minimum_identities_respected():
    result = split_by_identity(["a", "b"], calib_ratio=0.7, seed=1)
    assert len(result.calib_ids) == 1
    assert len(result.test_ids) == 1


def test_duplicate_identity_is_rejected():
    with pytest.raises(DatasetSplitError, match="duplicate identity"):
        split_by_identity(["a", "b", "a"])


def test_too_few_identities_is_rejected():
    with pytest.raises(DatasetSplitError, match="at least"):
        split_by_identity(["a"], calib_ratio=0.7, seed=1)


@pytest.mark.parametrize("ratio", [0.0, 1.0, -0.1, 1.2])
def test_invalid_ratio_is_rejected(ratio):
    with pytest.raises(DatasetSplitError, match="calib_ratio"):
        split_by_identity(["a", "b", "c"], calib_ratio=ratio)


def test_overlap_assertion_lists_leaking_identities():
    with pytest.raises(DatasetSplitError, match=r"calib&test=\['b'\]"):
        assert_no_identity_overlap(["a", "b"], ["b", "c"])
    with pytest.raises(DatasetSplitError, match="unknown"):
        assert_no_identity_overlap(["a"], ["b"], ["b"])
    assert_no_identity_overlap(["a"], ["b"], ["c"])
