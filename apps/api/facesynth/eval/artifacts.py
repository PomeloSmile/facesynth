"""Artifact writers for verification runs (JSON, CSV, Markdown)."""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..domain.calibration import CalibrationResult

PAIR_FIELDS = (
    "pair_id",
    "same_identity",
    "identity_a",
    "identity_b",
    "image_a",
    "image_b",
    "score",
    "decision",
    "error_type",
)


def write_json(path: str | Path, payload: Any) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def write_csv(
    path: str | Path, rows: Sequence[Mapping[str, Any]], fieldnames: Sequence[str]
) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fieldnames), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return target


def _fmt(value: float | None, digits: int = 4) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}f}"


def render_report(run_meta: Mapping[str, Any], metrics: Mapping[str, Any]) -> str:
    test = metrics["test"]
    thresholds = test["thresholds"]
    threshold_metrics = test["threshold_metrics"]
    gray = test["gray_zone"]
    bootstrap = test["bootstrap"]
    tar = test["tar_at_far"]
    calibration = metrics["calibration"]
    stub_flag = "STUB ONLY — NOT FOR ACCURACY REPORTING" if metrics.get("stub") else "real model"
    lines = [
        "# FaceSynth verification run",
        "",
        f"> **{stub_flag}.** "
        + (
            "This run uses deterministic stub colour images and StubEmbedder to exercise the "
            "pipeline and KC-1 mechanics. Do not cite these numbers as face-recognition accuracy."
            if metrics.get("stub")
            else "Thresholds were frozen from the calibration split before test evaluation."
        ),
        "",
        "## Run",
        "",
        "| field | value |",
        "|---|---|",
        f"| run_id | `{metrics['run_id']}` |",
        f"| created_at | {metrics['created_at']} |",
        f"| git_commit | {metrics.get('git_commit') or '-'} |",
        f"| dataset | `{metrics['dataset']['dataset_id']}` |",
        f"| model | `{metrics['model']['model_id']}` ({metrics['model']['dim']}-d) |",
        f"| protocol | {metrics['protocol']} |",
        "",
        "## Calibration (calibration identities only)",
        "",
        "| field | value |",
        "|---|---|",
        f"| calibration identities / pairs | {calibration['n_identities']} / "
        f"{calibration['n_genuine_pairs']} genuine, {calibration['n_impostor_pairs']} impostor |",
        f"| target FAR | {_fmt(calibration['target_far'])} |",
        f"| achieved FAR at tau | {_fmt(calibration['achieved_calib_far'])} |",
        f"| FRR at tau | {_fmt(calibration['achieved_calib_frr'])} |",
        f"| tau / tau_lo / delta | {_fmt(thresholds['tau'])} / {_fmt(thresholds['tau_lo'])} / "
        f"{_fmt(thresholds['delta'])} |",
        f"| auto FAR / auto FRR (review excluded) | {_fmt(gray['auto_far'])} / {_fmt(gray['auto_frr'])} |",
        f"| review rate | {_fmt(calibration['review_rate'])} (budget {_fmt(calibration['max_review_rate'])}) |",
        f"| constraint met | {calibration['constraint_met']} |",
        "",
        "## Test (thresholds frozen from calibration)",
        "",
        "| metric | value |",
        "|---|---|",
        f"| test identities | {test['identities']} |",
        f"| genuine / impostor pairs | {test['pairs']['genuine']} / {test['pairs']['impostor']} |",
        f"| FAR at tau | {_fmt(threshold_metrics['far'])} |",
        f"| FRR at tau | {_fmt(threshold_metrics['frr'])} |",
        f"| accuracy at tau | {_fmt(threshold_metrics['accuracy'])} |",
        f"| AUC | {_fmt(test['auc'])} |",
        f"| EER (approx.) | {_fmt(test['eer'])} |",
        f"| TAR@FAR=1% | {_fmt(tar['0.01']['tar'])} (FAR {_fmt(tar['0.01']['far'])}) |",
        f"| TAR@FAR=10% | {_fmt(tar['0.10']['tar'])} (FAR {_fmt(tar['0.10']['far'])}) |",
        f"| 95% CI for FAR (identity bootstrap) | [{_fmt(bootstrap['far']['low'])}, "
        f"{_fmt(bootstrap['far']['high'])}] |",
        f"| 95% CI for FRR (identity bootstrap) | [{_fmt(bootstrap['frr']['low'])}, "
        f"{_fmt(bootstrap['frr']['high'])}] |",
        "",
        "## Gray zone and errors on test",
        "",
        "| item | value |",
        "|---|---|",
        f"| accepted genuine | {gray['accepted_genuine']} |",
        f"| rejected genuine (FR) | {gray['rejected_genuine']} |",
        f"| genuine in review | {gray['review_genuine']} |",
        f"| accepted impostor (FA) | {gray['accepted_impostor']} |",
        f"| rejected impostor | {gray['rejected_impostor']} |",
        f"| impostor in review | {gray['review_impostor']} |",
        f"| review rate | {_fmt(gray['review_rate'])} |",
        f"| auto FAR / auto FRR | {_fmt(gray['auto_far'])} / {_fmt(gray['auto_frr'])} |",
        "",
        "Artifacts: `run.json`, `calibration.json`, `metrics.json`, `pairs.csv`, `errors.json`.",
        "",
    ]
    warnings = list(calibration.get("warnings") or [])
    if warnings:
        lines += ["## Warnings", ""] + [f"- {warning}" for warning in warnings] + [""]
    return "\n".join(lines)


def write_verification_artifacts(
    out_dir: str | Path,
    run_meta: Mapping[str, Any],
    calibration: CalibrationResult,
    metrics: Mapping[str, Any],
    pair_rows: Sequence[Mapping[str, Any]],
    false_accepts: Sequence[Mapping[str, Any]],
    false_rejects: Sequence[Mapping[str, Any]],
    reviews: Sequence[Mapping[str, Any]],
) -> list[Path]:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    written = [
        write_json(out_path / "run.json", run_meta),
        write_json(out_path / "calibration.json", calibration.to_dict()),
        write_json(out_path / "metrics.json", metrics),
        write_json(
            out_path / "errors.json",
            {
                "false_accepts": list(false_accepts),
                "false_rejects": list(false_rejects),
                "reviews": list(reviews),
            },
        ),
        write_csv(out_path / "pairs.csv", pair_rows, PAIR_FIELDS),
    ]
    report_path = out_path / "report.md"
    report_path.write_text(render_report(run_meta, metrics), encoding="utf-8", newline="\n")
    written.append(report_path)
    return written
