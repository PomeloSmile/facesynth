import math

import pytest
from facesynth.dataset.manifest import build_manifest
from facesynth.eval.identification import evaluate_identification


def _identity(label, split, ethnicity, image_ids):
    return {
        "label": label,
        "split": split,
        "ethnicity": ethnicity,
        "images": [
            {
                "image_id": image_id,
                "index": index,
                "rel_path": f"{label}/{index}.png",
                "sha256": "0" * 64,
                "width": 32,
                "height": 32,
            }
            for index, image_id in enumerate(image_ids)
        ],
    }


def _manifest():
    identities = [
        _identity("C1", "calib", "asian", ["C1_0", "C1_1"]),
        _identity("T1", "test", "asian", ["T1_0", "T1_1"]),
        _identity("T2", "test", "non_asian", ["T2_0", "T2_1"]),
        _identity("U1", "unknown", "asian", ["U1_0", "U1_1"]),
    ]
    return build_manifest(
        dataset_id="ident-test",
        name="identification unit fixture",
        preset="fixture",
        seed=1,
        source={"name": "unit-test"},
        selection={"note": "hand-built embeddings"},
        identities=identities,
    )


def _unit(*values):
    norm = math.sqrt(sum(value * value for value in values))
    return tuple(value / norm for value in values)


EMBEDDINGS = {
    "C1_0": _unit(1.0, 0.0, 0.0),
    "C1_1": _unit(1.0, 0.0, 0.0),
    "T1_0": _unit(0.0, 1.0, 0.0),
    "T1_1": _unit(0.2, 0.98, 0.0),
    "T2_0": _unit(0.0, 0.0, 1.0),
    "T2_1": _unit(0.0, 0.1, 1.0),
    # unknown probes that look very similar to T1's and T2's enrolment images
    "U1_0": _unit(0.1, 0.99, 0.0),
    "U1_1": _unit(0.2, 0.0, 0.98),
}


def test_gallery_is_one_enrolment_image_per_known_identity():
    result = evaluate_identification(_manifest(), EMBEDDINGS, tau=0.5, delta=0.1, margin=0.05)
    assert result["gallery"]["identities"] == 3  # C1, T1, T2 (calib + test)
    assert result["probes"] == {"known": 2, "unknown": 2}  # T1_1, T2_1 and U1_0, U1_1


def test_known_probes_identified_and_unknown_false_identify_at_low_tau():
    result = evaluate_identification(_manifest(), EMBEDDINGS, tau=0.5, delta=0.1, margin=0.05)
    metrics = result["metrics"]
    counts = result["counts"]
    assert metrics["closed_set_rank1"] == pytest.approx(1.0)
    assert metrics["known_identification_rate"] == pytest.approx(1.0)
    assert counts["known_identified_correct"] == 2
    # U1_0 ~ T1 and U1_1 ~ T2: both unknown probes get falsely identified at tau=0.5
    assert counts["unknown_false_identify"] == 2
    assert metrics["unknown_false_identify_rate"] == pytest.approx(1.0)
    assert metrics["open_set_accuracy"] == pytest.approx(2 / 4)
    assert len(result["errors"]) == 2
    assert all(error["known"] is False for error in result["errors"])


def test_higher_tau_moves_unknown_probes_out_of_false_identify():
    result = evaluate_identification(_manifest(), EMBEDDINGS, tau=0.999, delta=0.1, margin=0.05)
    counts = result["counts"]
    metrics = result["metrics"]
    assert counts["unknown_false_identify"] == 0
    assert counts["unknown_review"] + counts["unknown_not_identified"] == 2
    # probes with score 0.98 / 0.995 vs tau 0.999 fall below tau but stay in gray zone
    assert metrics["known_identification_rate"] == 0.0
    assert counts["known_review"] == 2
    assert metrics["closed_set_rank1"] == pytest.approx(1.0)


def test_margin_blocks_identification_when_top1_top2_are_close():
    manifest = _manifest()
    embeddings = dict(EMBEDDINGS)
    # make T1_1 close to both T1_0 and T2_0
    embeddings["T1_1"] = _unit(0.7, 1.0, 0.7)
    result = evaluate_identification(manifest, embeddings, tau=0.5, delta=0.1, margin=0.9)
    # gap between top1 and top2 is below the 0.9 margin, so the probe goes to review
    assert result["counts"]["known_review"] >= 1
    assert result["counts"]["known_identified_correct"] <= 1


def test_identification_requires_a_known_identity():
    identities = [_identity("U1", "unknown", "asian", ["U1_0"])]
    manifest = build_manifest(
        dataset_id="only-unknown",
        name="only unknown",
        preset="fixture",
        seed=1,
        source={"name": "unit-test"},
        selection={},
        identities=identities,
    )
    with pytest.raises(ValueError, match="known identity"):
        evaluate_identification(manifest, {"U1_0": (1.0, 0.0)}, tau=0.5, delta=0.1, margin=0.05)
