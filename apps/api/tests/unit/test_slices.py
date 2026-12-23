from facesynth.eval.slices import (
    GENUINE_ASIAN,
    GENUINE_NON_ASIAN,
    GENUINE_UNSPECIFIED,
    IMPOSTOR_CROSS,
    IMPOSTOR_WITH_UNSPECIFIED,
    IMPOSTOR_WITHIN_ASIAN,
    IMPOSTOR_WITHIN_NON_ASIAN,
    is_asian,
    pair_slice,
    summarize_slices,
)


def test_pair_slice_labels():
    assert pair_slice(same_identity=True, ethnicity_a="asian", ethnicity_b="asian") == (
        GENUINE_ASIAN
    )
    assert pair_slice(same_identity=True, ethnicity_a="non_asian", ethnicity_b="non_asian") == (
        GENUINE_NON_ASIAN
    )
    assert pair_slice(same_identity=True, ethnicity_a="unspecified", ethnicity_b="unspecified") == (
        GENUINE_UNSPECIFIED
    )
    assert pair_slice(same_identity=False, ethnicity_a="asian", ethnicity_b="asian") == (
        IMPOSTOR_WITHIN_ASIAN
    )
    assert pair_slice(same_identity=False, ethnicity_a="non_asian", ethnicity_b="non_asian") == (
        IMPOSTOR_WITHIN_NON_ASIAN
    )
    assert pair_slice(same_identity=False, ethnicity_a="asian", ethnicity_b="non_asian") == (
        IMPOSTOR_CROSS
    )
    assert pair_slice(same_identity=False, ethnicity_a="asian", ethnicity_b="unspecified") == (
        IMPOSTOR_WITH_UNSPECIFIED
    )
    assert is_asian("East Asian") is True
    assert is_asian("non_asian") is False
    assert is_asian(None) is False


def _row(slice_name, same_identity, score, decision="REJECT"):
    return {
        "slice": slice_name,
        "same_identity": same_identity,
        "score": score,
        "decision": decision,
    }


def test_summarize_slices_uses_one_frozen_threshold():
    tau = 0.6
    rows = [
        _row(GENUINE_ASIAN, True, 0.8, "ACCEPT"),
        _row(GENUINE_ASIAN, True, 0.5, "REJECT"),
        _row(GENUINE_ASIAN, True, 0.58, "REVIEW"),
        _row(IMPOSTOR_WITHIN_ASIAN, False, 0.7, "ACCEPT"),
        _row(IMPOSTOR_WITHIN_ASIAN, False, 0.2, "REJECT"),
        _row(GENUINE_NON_ASIAN, True, 0.9, "ACCEPT"),
        _row(IMPOSTOR_WITHIN_NON_ASIAN, False, 0.4, "REJECT"),
        _row(IMPOSTOR_CROSS, False, 0.3, "REJECT"),
    ]
    summary = summarize_slices(rows, tau)
    assert summary["threshold"] == tau
    asian = summary["asian"]
    assert asian["genuine"]["n_pairs"] == 3
    # accepted 1 of 3 at tau; the REVIEW pair counts as not accepted (conservative)
    assert asian["genuine"]["frr_at_tau"] == 2 / 3
    assert asian["genuine"]["auto_frr"] == 1 / 2
    assert asian["genuine"]["review_rate"] == 1 / 3
    assert asian["impostor"]["n_pairs"] == 2
    assert asian["impostor"]["far_at_tau"] == 1 / 2
    assert asian["impostor"]["auto_far"] == 0.5
    assert 0.0 <= asian["auc"] <= 1.0
    assert "tar_at_far_1pct" in asian

    non_asian = summary["non_asian"]
    assert non_asian["genuine"]["frr_at_tau"] == 0.0
    assert non_asian["impostor"]["far_at_tau"] == 0.0

    cross = summary["cross_ethnicity_impostor"]
    assert cross["n_pairs"] == 1
    assert cross["far_at_tau"] == 0.0
    assert summary["all"]["genuine"]["n_pairs"] == 4
    assert summary["all"]["impostor"]["n_pairs"] == 4
    assert set(summary["by_slice"]) == {
        GENUINE_ASIAN,
        IMPOSTOR_WITHIN_ASIAN,
        GENUINE_NON_ASIAN,
        IMPOSTOR_WITHIN_NON_ASIAN,
        IMPOSTOR_CROSS,
    }


def test_summarize_slices_empty_and_unspecified():
    empty = summarize_slices([], 0.5)
    assert empty["asian"]["genuine"] == {"n_pairs": 0}
    assert "auc" not in empty["asian"]

    rows = [
        _row(GENUINE_UNSPECIFIED, True, 0.9, "ACCEPT"),
        _row(IMPOSTOR_WITH_UNSPECIFIED, False, 0.1, "REJECT"),
    ]
    summary = summarize_slices(rows, 0.5)
    assert summary["unspecified"]["genuine"]["frr_at_tau"] == 0.0
    assert summary["unspecified"]["impostor"]["far_at_tau"] == 0.0
    assert summary["asian"]["genuine"]["n_pairs"] == 0
