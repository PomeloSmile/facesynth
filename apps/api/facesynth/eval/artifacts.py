"""Artifact writers and loaders for evaluation runs (JSON, CSV, NPY, Markdown)."""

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
    "ethnicity_a",
    "ethnicity_b",
    "slice",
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


def save_embeddings(out_path: str | Path, embeddings: Mapping[str, Sequence[float]]) -> list[str]:
    """Persist embeddings for the API: ``embeddings.npy`` + index, or JSON fallback."""

    directory = Path(out_path)
    directory.mkdir(parents=True, exist_ok=True)
    image_ids = sorted(embeddings)
    if not image_ids:
        return []
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy is a declared dependency
        np = None  # type: ignore[assignment]
    if np is not None:
        matrix = np.asarray(
            [list(embeddings[image_id]) for image_id in image_ids], dtype=np.float32
        )
        np.save(directory / "embeddings.npy", matrix)
        write_json(directory / "embeddings_index.json", {"image_ids": image_ids})
        return ["embeddings.npy", "embeddings_index.json"]
    write_json(
        directory / "embeddings.json",
        {image_id: [float(value) for value in embeddings[image_id]] for image_id in image_ids},
    )
    return ["embeddings.json"]


def load_embeddings(run_dir: str | Path) -> dict[str, list[float]]:
    directory = Path(run_dir)
    npy_path = directory / "embeddings.npy"
    index_path = directory / "embeddings_index.json"
    if npy_path.is_file() and index_path.is_file():
        import numpy as np

        matrix = np.load(npy_path)
        image_ids = json.loads(index_path.read_text(encoding="utf-8"))["image_ids"]
        if len(image_ids) != matrix.shape[0]:
            raise ValueError("embeddings index does not match matrix rows")
        return {
            image_id: [float(value) for value in matrix[row]]
            for row, image_id in enumerate(image_ids)
        }
    json_path = directory / "embeddings.json"
    if json_path.is_file():
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        return {key: [float(value) for value in value] for key, value in payload.items()}
    return {}


def _fmt(value: float | None, digits: int = 4) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}f}"


def _render_slices(slices: Mapping[str, Any]) -> list[str]:
    lines = [
        "## Ethnicity slices (frozen threshold tau)",
        "",
        "| slice | genuine pairs | FRR@tau | impostor pairs | FAR@tau | AUC | TAR@FAR=1% |",
        "|---|---|---|---|---|---|---|",
    ]
    for key in ("all", "asian", "non_asian", "unspecified"):
        block = slices.get(key)
        if not isinstance(block, Mapping):
            continue
        genuine = block.get("genuine", {})
        impostor = block.get("impostor", {})
        lines.append(
            "| {name} | {ng} | {frr} | {ni} | {far} | {auc} | {tar} |".format(
                name=key,
                ng=genuine.get("n_pairs", 0),
                frr=_fmt(genuine.get("frr_at_tau")),
                ni=impostor.get("n_pairs", 0),
                far=_fmt(impostor.get("far_at_tau")),
                auc=_fmt(block.get("auc")),
                tar=_fmt((block.get("tar_at_far_1pct") or {}).get("tar")),
            )
        )
    cross = slices.get("cross_ethnicity_impostor", {})
    if cross.get("n_pairs"):
        lines += [
            "",
            f"Cross-ethnicity impostor pairs: n={cross['n_pairs']}, "
            f"FAR@tau={_fmt(cross.get('far_at_tau'))}, mean score={_fmt(cross.get('mean_score'))}.",
        ]
    lines.append("")
    return lines


def _render_identification(ident: Mapping[str, Any]) -> list[str]:
    metrics = ident.get("metrics", {})
    counts = ident.get("counts", {})
    lines = [
        "## Identification 1:N (frozen tau, margin={})".format(
            _fmt(ident.get("thresholds", {}).get("margin"))
        ),
        "",
        "| item | value |",
        "|---|---|",
        f"| gallery identities | {ident.get('gallery', {}).get('identities', 0)} |",
        f"| known probes / unknown probes | {ident.get('probes', {}).get('known', 0)} / "
        f"{ident.get('probes', {}).get('unknown', 0)} |",
        f"| closed-set Rank-1 / Rank-5 | {_fmt(metrics.get('closed_set_rank1'))} / "
        f"{_fmt(metrics.get('closed_set_rank5'))} |",
        f"| known identification rate | {_fmt(metrics.get('known_identification_rate'))} |",
        f"| known misidentification rate | {_fmt(metrics.get('known_misidentification_rate'))} |",
        f"| known review / not identified | {counts.get('known_review', 0)} / "
        f"{counts.get('known_not_identified', 0)} |",
        f"| unknown false-identify rate | {_fmt(metrics.get('unknown_false_identify_rate'))} |",
        f"| unknown review / not identified | {counts.get('unknown_review', 0)} / "
        f"{counts.get('unknown_not_identified', 0)} |",
        "",
    ]
    return lines


def render_report(
    run_meta: Mapping[str, Any],
    metrics: Mapping[str, Any],
    slices: Mapping[str, Any] | None = None,
    identification: Mapping[str, Any] | None = None,
) -> str:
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
        f"| auto FAR / auto FRR (review excluded) | {_fmt(gray['auto_far'])} / "
        f"{_fmt(gray['auto_frr'])} |",
        f"| review rate | {_fmt(calibration['review_rate'])} "
        f"(budget {_fmt(calibration['max_review_rate'])}) |",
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
    ]
    pair_protocol = metrics.get("pair_protocol")
    if isinstance(pair_protocol, Mapping) and pair_protocol.get("impostor_sampled"):
        lines += [
            f"Impostor pairs were deterministically sampled: {pair_protocol['test_impostor_used']} "
            f"of {pair_protocol['test_impostor_total']} test pairs "
            f"(seed {pair_protocol['seed']}).",
            "",
        ]
    lines += [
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
    ]
    if slices:
        lines += _render_slices(slices)
    if identification:
        lines += _render_identification(identification)
    lines += [
        "Artifacts: `run.json`, `calibration.json`, `metrics.json`, `pairs.csv`, `errors.json`, "
        "`slices.json`, `identification.json`, embeddings.",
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
    *,
    embeddings: Mapping[str, Sequence[float]] | None = None,
    slices: Mapping[str, Any] | None = None,
    identification: Mapping[str, Any] | None = None,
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
    if embeddings:
        save_embeddings(out_path, embeddings)
    if slices is not None:
        written.append(write_json(out_path / "slices.json", slices))
    if identification is not None:
        written.append(write_json(out_path / "identification.json", identification))
    report_path = out_path / "report.md"
    report_path.write_text(
        render_report(run_meta, metrics, slices, identification),
        encoding="utf-8",
        newline="\n",
    )
    written.append(report_path)
    return written
