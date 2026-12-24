"""Recompute 1:N identification over a grid of top1-top2 margins from stored embeddings.

The sweep uses the frozen threshold (``tau``/``delta``) and the embeddings already
saved by a verification run; nothing is re-embedded and the threshold never moves.
This is the CLI-ised form of the ad-hoc margin analysis used for the report tables
6-9a (CASIA) and 6-9c (DigiFace).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .artifacts import load_embeddings
from .identification import evaluate_identification

DEFAULT_MARGINS: tuple[float, ...] = (0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20)

_SWEEP_NOTE = (
    "same frozen tau/delta and embeddings as the run; only the 1:N top1-top2 margin changes"
)


def _format_margin(margin: float) -> str:
    return f"{margin:g}"


def sweep_margins(
    manifest: Mapping[str, Any],
    embeddings: Mapping[str, Sequence[float]],
    *,
    tau: float,
    delta: float,
    margins: Sequence[float] = DEFAULT_MARGINS,
) -> dict[str, Any]:
    """Run ``evaluate_identification`` once per margin and return a JSON-able payload."""

    cleaned = sorted({float(value) for value in margins})
    if not cleaned:
        raise ValueError("at least one margin is required")
    for value in cleaned:
        if value != value or value < 0:  # NaN or negative
            raise ValueError(f"margin must be finite and >= 0, got {value!r}")
    rows: dict[str, dict[str, Any]] = {}
    for margin in cleaned:
        result = evaluate_identification(manifest, embeddings, tau=tau, delta=delta, margin=margin)
        counts, metrics = result["counts"], result["metrics"]
        rows[_format_margin(margin)] = {
            "known_probes": counts["known_probes"],
            "known_identified_correct": counts["known_identified_correct"],
            "known_identified_wrong": counts["known_identified_wrong"],
            "known_review": counts["known_review"],
            "known_not_identified": counts["known_not_identified"],
            "known_identification_rate": metrics["known_identification_rate"],
            "known_misidentification_rate": metrics["known_misidentification_rate"],
            "known_review_rate": metrics["known_review_rate"],
            "unknown_probes": counts["unknown_probes"],
            "unknown_false_identify": counts["unknown_false_identify"],
            "unknown_false_identify_rate": metrics["unknown_false_identify_rate"],
            "unknown_review_rate": metrics["unknown_review_rate"],
            "unknown_not_identified_rate": metrics["unknown_not_identified_rate"],
            "closed_set_rank1": metrics["closed_set_rank1"],
            "closed_set_rank5": metrics["closed_set_rank5"],
            "open_set_accuracy": metrics["open_set_accuracy"],
        }
    return {
        "tau": float(tau),
        "delta": float(delta),
        "note": _SWEEP_NOTE,
        "margins": cleaned,
        "sweep": rows,
    }


def load_run_manifest(
    run_dir: str | Path, manifest_path: str | Path | None = None
) -> dict[str, Any]:
    """Load the manifest referenced by ``run.json`` (or an explicit override)."""

    directory = Path(run_dir)
    if manifest_path is None:
        run_meta = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        manifest_path = run_meta.get("manifest_path")
        if not manifest_path:
            raise ValueError("run.json has no manifest_path; pass --manifest explicitly")
    resolved = Path(manifest_path)
    if not resolved.is_file():
        raise FileNotFoundError(f"manifest not found: {resolved}")
    return json.loads(resolved.read_text(encoding="utf-8"))


def run_margin_sweep(
    run_dir: str | Path,
    *,
    manifest_path: str | Path | None = None,
    margins: Sequence[float] = DEFAULT_MARGINS,
    out_name: str = "margin_sweep.json",
) -> dict[str, Any]:
    """Sweep margins for one completed run and write ``margin_sweep.json`` in the run dir."""

    directory = Path(run_dir)
    if not directory.is_dir():
        raise FileNotFoundError(f"run directory not found: {directory}")
    calibration_path = directory / "calibration.json"
    if not calibration_path.is_file():
        raise FileNotFoundError(f"calibration.json not found in {directory}")
    calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
    embeddings = load_embeddings(directory)
    if not embeddings:
        raise ValueError(f"no stored embeddings found in {directory}")
    manifest = load_run_manifest(directory, manifest_path)
    payload = sweep_margins(
        manifest,
        embeddings,
        tau=float(calibration["tau"]),
        delta=float(calibration["delta"]),
        margins=margins,
    )
    payload["run_id"] = directory.name
    payload["manifest"] = str(manifest_path) if manifest_path else None
    if payload["manifest"] is None:
        run_meta = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        payload["manifest"] = run_meta.get("manifest_path")
    target = directory / out_name
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    payload["written_to"] = str(target)
    return payload


def render_sweep_table(payload: Mapping[str, Any]) -> list[str]:
    """Human-readable table for the CLI (matches the columns printed for the report)."""

    lines = [
        f"margin sweep for {payload.get('run_id')} (tau={payload['tau']:.6f}, delta={payload['delta']:g})",
        f"  {'margin':>6}  {'known_id':>8}  {'known_misid':>11}  {'unknown_false_id':>16}  "
        f"{'unknown_review':>14}  {'rank1':>7}",
    ]
    for key, row in payload["sweep"].items():
        lines.append(
            f"  {key:>6}  {row['known_identification_rate'] * 100:7.2f}%  "
            f"{row['known_misidentification_rate'] * 100:10.2f}%  "
            f"{row['unknown_false_identify_rate'] * 100:15.2f}%  "
            f"{row['unknown_review_rate'] * 100:13.2f}%  {row['closed_set_rank1'] * 100:6.2f}%"
        )
    if payload.get("written_to"):
        lines.append(f"written: {payload['written_to']}")
    return lines
