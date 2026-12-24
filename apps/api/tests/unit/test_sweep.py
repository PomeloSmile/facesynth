"""Tests for eval/sweep.py and the `sweep-margin` CLI subcommand."""

from __future__ import annotations

import json
import math

import pytest
from facesynth.cli import main as cli_main
from facesynth.dataset.manifest import build_manifest
from facesynth.eval.artifacts import save_embeddings
from facesynth.eval.sweep import render_sweep_table, run_margin_sweep, sweep_margins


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
        dataset_id="sweep-test",
        name="sweep unit fixture",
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
    "U1_0": _unit(0.1, 0.99, 0.0),
    "U1_1": _unit(0.2, 0.0, 0.98),
}


def test_sweep_margins_reduces_unknown_false_identify_as_margin_grows():
    payload = sweep_margins(_manifest(), EMBEDDINGS, tau=0.5, delta=0.1, margins=[0.05, 0.95])
    assert payload["tau"] == 0.5 and payload["delta"] == 0.1
    assert payload["margins"] == [0.05, 0.95]
    low, high = payload["sweep"]["0.05"], payload["sweep"]["0.95"]
    # low margin: user U1_0 is falsely accepted as T1 (top1 ~0.998 vs top2 ~0.1)
    assert low["unknown_false_identify"] >= 1
    assert low["unknown_false_identify_rate"] > high["unknown_false_identify_rate"]
    # high margin: gaps are below 0.95, so probes go to review instead of being hard-identified
    assert high["unknown_false_identify"] == 0
    assert high["unknown_review_rate"] > low["unknown_review_rate"]
    assert payload["sweep"]["0.95"]["closed_set_rank1"] == pytest.approx(low["closed_set_rank1"])


def test_sweep_margins_rejects_empty_or_negative_margins():
    with pytest.raises(ValueError, match="at least one margin"):
        sweep_margins(_manifest(), EMBEDDINGS, tau=0.5, delta=0.1, margins=[])
    with pytest.raises(ValueError, match="finite and >= 0"):
        sweep_margins(_manifest(), EMBEDDINGS, tau=0.5, delta=0.1, margins=[-0.1])


def _make_run_dir(tmp_path):
    run_dir = tmp_path / "run-x"
    run_dir.mkdir()
    manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    (run_dir / "run.json").write_text(
        json.dumps({"run_id": "run-x", "manifest_path": str(manifest_path)}), encoding="utf-8"
    )
    (run_dir / "calibration.json").write_text(
        json.dumps({"tau": 0.5, "delta": 0.1, "tau_hi": 0.5, "tau_lo": 0.4}), encoding="utf-8"
    )
    save_embeddings(run_dir, EMBEDDINGS)
    return run_dir, manifest_path


def test_run_margin_sweep_writes_artifact_and_cli_prints_table(tmp_path, capsys):
    run_dir, _ = _make_run_dir(tmp_path)
    payload = run_margin_sweep(run_dir, margins=[0.05, 0.5])
    target = run_dir / "margin_sweep.json"
    assert target.is_file()
    saved = json.loads(target.read_text(encoding="utf-8"))
    assert saved["run_id"] == "run-x"
    assert set(saved["sweep"]) == {"0.05", "0.5"}
    assert "note" in saved and "frozen" in saved["note"]
    assert payload["written_to"] == str(target)

    lines = render_sweep_table(saved)
    assert "margin sweep for run-x" in lines[0]
    assert len(lines) == 2 + len(saved["sweep"])  # title + column header + one row per margin
    payload_with_target = dict(saved, written_to=str(target))
    assert "written:" in render_sweep_table(payload_with_target)[-1]

    capsys.readouterr()
    code = cli_main(["sweep-margin", "--run-dir", str(run_dir), "--margins", "0.05", "0.5"])
    out = capsys.readouterr().out
    assert code == 0
    assert "margin sweep for run-x" in out and "unknown_false_id" in out


def test_cli_sweep_margin_errors(tmp_path, capsys):
    capsys.readouterr()
    assert cli_main(["sweep-margin"]) == 2
    assert "specify --run-id or --run-dir" in capsys.readouterr().err
    assert cli_main(["sweep-margin", "--run-dir", str(tmp_path / "missing")]) == 1
    assert "margin sweep failed" in capsys.readouterr().err


def test_run_margin_sweep_requires_manifest_override_when_run_json_lacks_it(tmp_path):
    run_dir, manifest_path = _make_run_dir(tmp_path)
    (run_dir / "run.json").write_text(json.dumps({"run_id": "run-x"}), encoding="utf-8")
    with pytest.raises(ValueError, match="no manifest_path"):
        run_margin_sweep(run_dir, margins=[0.05])
    payload = run_margin_sweep(run_dir, manifest_path=manifest_path, margins=[0.05])
    assert payload["sweep"]["0.05"]["known_probes"] == 2
