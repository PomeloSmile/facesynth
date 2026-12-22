import copy
import csv
import hashlib
import json
from pathlib import Path

import pytest
from facesynth.cli import main
from facesynth.dataset.manifest import (
    ManifestError,
    build_manifest,
    load_manifest,
    manifest_sha256,
    save_manifest,
    validate_manifest,
)
from facesynth.dataset.stub import (
    STUB_PALETTE,
    STUB_VARIANTS,
    make_stub_dataset,
    render_stub_ppm,
)
from facesynth.eval.pairs import expected_pair_counts, pairs_for_split
from facesynth.eval.runner import cosine_similarity, run_verification
from facesynth.ml.stub_backend import StubEmbedder


def _read_metrics(out_dir: Path) -> dict:
    return json.loads((out_dir / "metrics.json").read_text(encoding="utf-8"))


def test_stub_dataset_manifest_and_counts(tmp_path):
    root = tmp_path / "stub"
    manifest = make_stub_dataset(root, seed=7)
    loaded = load_manifest(root / "manifest.json")
    assert loaded == manifest

    counts = manifest["counts"]
    assert counts["identities_total"] == 6
    assert counts["images_total"] == 18
    assert counts["calib_identities"] == 4
    assert counts["test_identities"] == 2
    assert counts["calib_images"] == 12
    assert counts["test_images"] == 6
    assert not set(manifest["split"]["calib"]) & set(manifest["split"]["test"])
    assert manifest["manifest_sha256"] == manifest_sha256(manifest)

    # Same seed reproduces the same files and manifest hash.
    root_again = tmp_path / "stub-again"
    manifest_again = make_stub_dataset(root_again, seed=7)
    assert manifest_again["manifest_sha256"] == manifest["manifest_sha256"]
    assert (root_again / "manifest.json").read_bytes() == (root / "manifest.json").read_bytes()


def test_pair_generation_counts(tmp_path):
    manifest = make_stub_dataset(tmp_path / "stub", seed=7)
    calib = pairs_for_split(manifest, "calib")
    test = pairs_for_split(manifest, "test")
    assert calib.counts() == expected_pair_counts(4, 3) == {"genuine": 12, "impostor": 54}
    assert test.counts() == expected_pair_counts(2, 3) == {"genuine": 6, "impostor": 9}
    assert all(pair.same_identity for pair in calib.genuine)
    assert all(not pair.same_identity for pair in calib.impostor)
    assert all(pair.identity_a == pair.identity_b for pair in calib.genuine)


def test_manifest_tampering_is_rejected(tmp_path):
    manifest = make_stub_dataset(tmp_path / "stub", seed=7)

    bad_counts = copy.deepcopy(manifest)
    bad_counts["counts"]["images_total"] += 1
    with pytest.raises(ManifestError, match="counts mismatch"):
        validate_manifest(bad_counts)

    bad_split = copy.deepcopy(manifest)
    bad_split["split"]["test"].append(bad_split["split"]["calib"][0])
    with pytest.raises(ManifestError, match="does not match identities"):
        validate_manifest(bad_split)

    bad_hash = copy.deepcopy(manifest)
    bad_hash["name"] = "tampered"
    with pytest.raises(ManifestError, match="manifest_sha256"):
        validate_manifest(bad_hash)

    bad_path = copy.deepcopy(manifest)
    bad_path["identities"][0]["images"][0]["rel_path"] = "../escape.ppm"
    with pytest.raises(ManifestError, match="rel_path"):
        validate_manifest(bad_path)


def test_verification_run_writes_consistent_artifacts(tmp_path):
    root = tmp_path / "stub"
    manifest = make_stub_dataset(root, seed=7)
    out = tmp_path / "run"
    metrics = run_verification(
        manifest,
        root,
        out,
        StubEmbedder(),
        target_far=0.2,
        max_review_rate=0.10,
        seed=123,
        n_boot=40,
        run_id="test-run",
        created_at="2026-12-22T00:00:00Z",
        git_commit="abcdef0",
    )

    for name in (
        "run.json",
        "calibration.json",
        "metrics.json",
        "pairs.csv",
        "errors.json",
        "report.md",
    ):
        assert (out / name).is_file(), name
    assert _read_metrics(out) == metrics
    assert metrics["run_id"] == "test-run"
    assert metrics["stub"] is True
    assert metrics["git_commit"] == "abcdef0"

    calibration = metrics["calibration"]
    test = metrics["test"]
    thresholds = test["thresholds"]
    assert calibration["n_identities"] == 4
    assert calibration["n_genuine_pairs"] == 12
    assert calibration["n_impostor_pairs"] == 54
    assert test["identities"] == 2
    assert test["pairs"] == {"genuine": 6, "impostor": 9}
    assert thresholds["tau"] == calibration["tau"]
    assert thresholds["tau_lo"] == calibration["tau_lo"]
    assert thresholds["tau_lo"] == pytest.approx(thresholds["tau"] - thresholds["delta"])

    gray = test["gray_zone"]
    assert gray["accepted_genuine"] + gray["rejected_genuine"] + gray["review_genuine"] == 6
    assert gray["accepted_impostor"] + gray["rejected_impostor"] + gray["review_impostor"] == 9
    confusion = test["threshold_metrics"]["confusion"]
    assert confusion["tp"] == gray["accepted_genuine"]
    assert confusion["fn"] == gray["rejected_genuine"] + gray["review_genuine"]
    assert confusion["fp"] == gray["accepted_impostor"]
    assert confusion["tn"] == gray["rejected_impostor"] + gray["review_impostor"]

    bootstrap = test["bootstrap"]
    assert bootstrap["n_identities"] == 2
    assert bootstrap["n_boot"] == 40
    assert bootstrap["far"]["point"] == pytest.approx(test["threshold_metrics"]["far"])
    assert bootstrap["frr"]["point"] == pytest.approx(test["threshold_metrics"]["frr"])

    with (out / "pairs.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 15
    assert (
        sum(1 for row in rows if row["error_type"] == "FA")
        == metrics["error_summary"]["false_accepts"]
    )
    assert (
        sum(1 for row in rows if row["error_type"] == "FR")
        == metrics["error_summary"]["false_rejects"]
    )
    errors = json.loads((out / "errors.json").read_text(encoding="utf-8"))
    assert len(errors["false_accepts"]) == metrics["error_summary"]["false_accepts"]
    assert len(errors["false_rejects"]) == metrics["error_summary"]["false_rejects"]
    assert len(errors["reviews"]) == metrics["error_summary"]["review_pairs"]
    assert "STUB ONLY" in (out / "report.md").read_text(encoding="utf-8")


def test_verification_run_is_deterministic(tmp_path):
    root = tmp_path / "stub"
    manifest = make_stub_dataset(root, seed=7)
    common = {
        "target_far": 0.2,
        "max_review_rate": 0.10,
        "seed": 123,
        "n_boot": 30,
        "run_id": "det-run",
        "created_at": "2026-12-22T00:00:00Z",
    }
    first = run_verification(manifest, root, tmp_path / "run-a", StubEmbedder(), **common)
    second = run_verification(manifest, root, tmp_path / "run-b", StubEmbedder(), **common)
    assert first == second
    assert (tmp_path / "run-a" / "metrics.json").read_bytes() == (
        tmp_path / "run-b" / "metrics.json"
    ).read_bytes()


def _perturb_test_identities(root: Path, manifest: dict) -> dict:
    """Rewrite only test-identity images with different colours and re-hash them."""

    identities = copy.deepcopy(manifest["identities"])
    for identity in identities:
        if identity["split"] != "test":
            continue
        original_index = int(identity["label"].split("_")[-1])
        color = STUB_PALETTE[(original_index + 3) % len(STUB_PALETTE)]
        for image in identity["images"]:
            payload = render_stub_ppm(color, *STUB_VARIANTS[image["index"]])
            (root / image["rel_path"]).write_bytes(payload)
            image["sha256"] = hashlib.sha256(payload).hexdigest()
    updated = build_manifest(
        dataset_id=f"{manifest['dataset_id']}-test-perturbed",
        name=f"{manifest['name']} (test identities perturbed)",
        preset=manifest["preset"],
        seed=manifest["seed"],
        source=manifest["source"],
        selection=manifest["selection"],
        identities=identities,
    )
    save_manifest(root / "manifest.json", updated)
    return updated


def test_frozen_thresholds_do_not_depend_on_test_data(tmp_path):
    root_a = tmp_path / "stub-a"
    root_b = tmp_path / "stub-b"
    manifest_a = make_stub_dataset(root_a, seed=7)
    manifest_b = make_stub_dataset(root_b, seed=7)
    manifest_b = _perturb_test_identities(root_b, manifest_b)
    assert manifest_b["manifest_sha256"] != manifest_a["manifest_sha256"]

    common = {
        "target_far": 0.2,
        "max_review_rate": 0.10,
        "seed": 123,
        "n_boot": 20,
        "created_at": "2026-12-22T00:00:00Z",
    }
    metrics_a = run_verification(
        manifest_a, root_a, tmp_path / "run-a", StubEmbedder(), run_id="a", **common
    )
    metrics_b = run_verification(
        manifest_b, root_b, tmp_path / "run-b", StubEmbedder(), run_id="b", **common
    )

    assert metrics_a["calibration"] == metrics_b["calibration"]
    assert metrics_a["test"]["thresholds"] == metrics_b["test"]["thresholds"]

    rows_a = (tmp_path / "run-a" / "pairs.csv").read_text(encoding="utf-8")
    rows_b = (tmp_path / "run-b" / "pairs.csv").read_text(encoding="utf-8")
    assert rows_a != rows_b  # test scores actually changed


def test_cosine_similarity_properties():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    with pytest.raises(ValueError, match="dims differ"):
        cosine_similarity([1.0], [1.0, 2.0])
    with pytest.raises(ValueError, match="zero vector"):
        cosine_similarity([0.0, 0.0], [1.0, 0.0])


def test_cli_smoke(tmp_path, capsys):
    data_dir = tmp_path / "cli-stub"
    out_dir = tmp_path / "cli-run"
    assert main(["synth", "--preset", "stub-mini", "--out", str(data_dir), "--seed", "7"]) == 0
    manifest_path = data_dir / "manifest.json"
    assert manifest_path.is_file()
    assert main(["validate", "--manifest", str(manifest_path)]) == 0
    assert (
        main(
            [
                "eval",
                "--manifest",
                str(manifest_path),
                "--out",
                str(out_dir),
                "--target-far",
                "0.2",
                "--bootstrap",
                "20",
                "--run-id",
                "cli-run",
            ]
        )
        == 0
    )
    assert (out_dir / "metrics.json").is_file()
    captured = capsys.readouterr()
    assert "manifest OK" in captured.out
    assert "STUB PIPELINE RUN" in captured.out
