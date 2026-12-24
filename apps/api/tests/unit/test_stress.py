"""Tests for deterministic stress probes and frozen-threshold stress scoring."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from facesynth.dataset.stress import FACTORS, degrade, generate_stress
from facesynth.eval.stress import evaluate_stress, render_stress_table
from PIL import Image

SIZE = 28


def _norm(vector: tuple[float, ...]) -> tuple[float, ...]:
    length = math.sqrt(sum(v * v for v in vector))
    return tuple(v / length for v in vector)


def _toy_manifest(tmp_path: Path) -> dict:
    root = tmp_path / "data"
    identities = []
    for label, split, count in (("id_a", "test", 3), ("id_b", "test", 2), ("id_c", "calib", 1)):
        images = []
        for k in range(count):
            path = root / label / f"{k}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (SIZE, SIZE), (30 + k * 60, 90, 120)).save(path)
            images.append({"image_id": f"{label}_{k}", "index": k, "rel_path": f"{label}/{k}.png"})
        identities.append({"label": label, "split": split, "images": images})
    return {"dataset_id": "toy-v1", "identities": identities}


def _patterned_source() -> Image.Image:
    image = Image.new("RGB", (32, 32))
    pixels = image.load()
    for y in range(32):
        for x in range(32):
            pixels[x, y] = ((x * 7 + y * 3) % 256, (x * 5) % 256, (y * 11) % 256)
    return image


@pytest.mark.parametrize("factor", FACTORS)
def test_degrade_is_deterministic_and_keeps_size(tmp_path, factor):
    source = _patterned_source()
    first = degrade(source, factor, seed=7)
    second = degrade(source, factor, seed=7)
    assert first.mode == "RGB"
    assert first.size == source.size
    assert first.tobytes() == second.tobytes()
    assert first.tobytes() != source.tobytes()


def test_degrade_rejects_unknown_factor():
    with pytest.raises(ValueError, match="unknown stress factor"):
        degrade(Image.new("RGB", (8, 8)), "fog")


def test_generate_stress_writes_one_probe_per_factor_per_test_identity(tmp_path):
    manifest = _toy_manifest(tmp_path)
    out = tmp_path / "probes"
    payload = generate_stress(
        manifest, tmp_path / "data", out, factors=("blur", "dark", "noise"), seed=3
    )
    assert payload["counts"] == {"identities": 2, "factors": 3, "probes": 6}
    assert (out / "stress_probes.json").is_file()
    factors = {probe["factor"] for probe in payload["probes"]}
    assert factors == {"blur", "dark", "noise"}
    identities = {probe["identity"] for probe in payload["probes"]}
    assert identities == {"id_a", "id_b"}  # calib identity skipped
    for probe in payload["probes"]:
        assert (out / probe["path"]).is_file()
        assert probe["image_id"] == f"stress_{probe['factor']}_{probe['identity']}"
    # median-index image is used as the probe source
    assert {p["source_image"] for p in payload["probes"] if p["identity"] == "id_a"} == {"id_a_1"}


def test_evaluate_stress_uses_frozen_tau_and_excludes_source_image(tmp_path):
    manifest = _toy_manifest(tmp_path)
    embeddings = {
        "id_a_0": _norm((1.0, 0.0, 0.0)),  # source, excluded from the genuine gallery
        "id_a_1": _norm((1.0, 0.0, 0.0)),
        "id_a_2": _norm((0.0, 1.0, 0.0)),
        "id_b_0": _norm((0.99, 0.14, 0.0)),
        "id_b_1": _norm((0.0, 0.0, 1.0)),
    }
    probes = [
        {"image_id": "p_blur", "factor": "blur", "identity": "id_a", "source_image": "id_a_0"},
        {"image_id": "p_dark", "factor": "dark", "identity": "id_a", "source_image": "id_a_0"},
        {"image_id": "p_noise", "factor": "noise", "identity": "id_a", "source_image": "id_a_0"},
    ]
    probe_vectors = {
        # cos with id_a_1 = 0.95 -> ACCEPT; cos with id_b_0 = 0.9929 -> impostor above tau
        "p_blur": _norm((0.95, 0.3122, 0.0)),
        # cos with id_a_1 = 0.87 -> inside [tau_lo, tau) -> REVIEW
        "p_dark": _norm((0.87, 0.493, 0.0)),
        # orthogonal to id_a_1 -> 0 below tau_lo -> REJECT
        "p_noise": (0.0, 0.0, 1.0),
    }
    payload = evaluate_stress(
        manifest,
        embeddings,
        probe_vectors,
        probes,
        tau=0.9,
        delta=0.05,
    )
    assert payload["tau"] == 0.9 and payload["tau_lo"] == pytest.approx(0.85)
    assert payload["counts"]["probes"] == 3

    blur = payload["factors"]["blur"]
    assert blur["accepted"] == 1 and blur["frr_at_tau"] == 0.0
    assert blur["top_impostor_ge_tau_rate"] == 1.0  # id_b_0 reaches 0.9929 >= 0.9
    assert blur["review"] == 0

    dark = payload["factors"]["dark"]
    assert dark["review"] == 1 and dark["frr_at_tau"] == 1.0
    assert dark["auto_frr"] == 0.0 and dark["review_rate"] == 1.0

    noise = payload["factors"]["noise"]
    assert noise["rejected"] == 1 and noise["frr_at_tau"] == 1.0 and noise["review_rate"] == 0.0

    # the excluded source image is not used as a genuine match: blur scores 0.95 via id_a_1,
    # not 1.0 via id_a_0 (a leak would have produced 1.0 and marked ACCEPT for noise too)
    blur_row = next(row for row in payload["probes"] if row["image_id"] == "p_blur")
    assert blur_row["genuine"] == pytest.approx(0.95, abs=1e-3)

    # baseline is the original source image scored against the same gallery
    assert payload["baseline"]["n"] == 3
    assert payload["baseline"]["mean_genuine"] == pytest.approx(1.0, abs=1e-3)

    table = render_stress_table(payload)
    assert any("blur" in line for line in table)
    assert any("baseline" in line for line in table)


def test_factory_exposes_second_comparison_model():
    from facesynth.ml.factory import SUPPORTED_MODELS

    assert "arcface_r100" in SUPPORTED_MODELS
