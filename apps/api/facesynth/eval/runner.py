"""End-to-end evaluation runner.

Flow: manifest -> embeddings -> calibration pairs -> KC-1 calibration -> frozen
test evaluation -> identity-cluster bootstrap -> ethnicity slices -> 1:N
identification -> artifacts.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..dataset.manifest import manifest_sha256, validate_manifest
from ..domain.calibration import (
    DEFAULT_DELTA_CANDIDATES,
    CalibrationError,
    cluster_bootstrap,
    fit_calibrator,
)
from ..domain.decision import Decision, decide_verify
from ..domain.metrics import (
    accuracy_at_threshold,
    confusion_at_threshold,
    equal_error_rate,
    roc_auc,
    tar_at_far,
)
from .artifacts import write_verification_artifacts
from .identification import evaluate_identification
from .pairs import Pair, pairs_for_split
from .slices import pair_slice, summarize_slices


def cosine_similarity(vector_a: Sequence[float], vector_b: Sequence[float]) -> float:
    if len(vector_a) != len(vector_b):
        raise ValueError(f"embedding dims differ: {len(vector_a)} vs {len(vector_b)}")
    if not vector_a:
        raise ValueError("embeddings must not be empty")
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for raw_a, raw_b in zip(vector_a, vector_b, strict=True):
        value_a = float(raw_a)
        value_b = float(raw_b)
        dot += value_a * value_b
        norm_a += value_a * value_a
        norm_b += value_b * value_b
    if norm_a == 0.0 or norm_b == 0.0:
        raise ValueError("cosine similarity is undefined for a zero vector")
    value = dot / math.sqrt(norm_a * norm_b)
    if not math.isfinite(value):
        raise ValueError("cosine similarity produced a non-finite value")
    return max(-1.0, min(1.0, value))


def embed_manifest(
    manifest: Mapping[str, Any], data_root: str | Path, embedder: Any
) -> dict[str, tuple[float, ...]]:
    """Embed every image of the manifest; batches when the embedder supports it."""

    root = Path(data_root)
    image_ids: list[str] = []
    paths: list[Path] = []
    for identity in manifest["identities"]:
        for image in identity["images"]:
            image_ids.append(image["image_id"])
            paths.append(root / image["rel_path"])
    if hasattr(embedder, "embed_many"):
        vectors = list(embedder.embed_many(paths))
    else:
        vectors = [embedder.embed_file(path) for path in paths]
    if len(vectors) != len(image_ids):
        raise ValueError(f"embedder returned {len(vectors)} vectors for {len(image_ids)} images")
    return {
        image_id: tuple(float(value) for value in vector)
        for image_id, vector in zip(image_ids, vectors, strict=True)
    }


def _score_pairs(
    pairs: Sequence[Pair], embeddings: Mapping[str, Sequence[float]]
) -> list[tuple[Pair, float]]:
    """Cosine similarity for each pair, vectorised with NumPy when available."""

    if not pairs:
        return []
    for pair in pairs:
        if pair.image_a not in embeddings or pair.image_b not in embeddings:
            raise KeyError(f"missing embedding for pair {pair.pair_id}")
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy is a declared dependency
        return [
            (pair, cosine_similarity(embeddings[pair.image_a], embeddings[pair.image_b]))
            for pair in pairs
        ]
    used = sorted({pair.image_a for pair in pairs} | {pair.image_b for pair in pairs})
    index = {image_id: row for row, image_id in enumerate(used)}
    matrix = np.asarray([embeddings[image_id] for image_id in used], dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[1] == 0:
        raise ValueError("embeddings must be non-empty vectors of equal length")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise ValueError("cosine similarity is undefined for a zero vector")
    matrix = matrix / norms
    left = np.fromiter((index[pair.image_a] for pair in pairs), dtype=np.int64, count=len(pairs))
    right = np.fromiter((index[pair.image_b] for pair in pairs), dtype=np.int64, count=len(pairs))
    scores = np.einsum("ij,ij->i", matrix[left], matrix[right])
    scores = np.clip(scores, -1.0, 1.0)
    return [(pair, float(score)) for pair, score in zip(pairs, scores, strict=True)]


def run_verification(
    manifest: Mapping[str, Any],
    data_root: str | Path,
    out_dir: str | Path,
    embedder: Any,
    *,
    target_far: float,
    delta_candidates: Sequence[float] = DEFAULT_DELTA_CANDIDATES,
    max_review_rate: float = 0.10,
    seed: int = 20261012,
    n_boot: int = 1000,
    run_id: str | None = None,
    created_at: str | None = None,
    git_commit: str | None = None,
    max_impostor_pairs: int | None = None,
    include_slices: bool = True,
    include_identification: bool = True,
    margin: float = 0.05,
    manifest_path: str | None = None,
) -> dict[str, Any]:
    """Run calibration + frozen test evaluation and write artifacts.

    Returns the metrics dictionary (also written to ``metrics.json``).
    """

    validate_manifest(manifest)
    if int(n_boot) < 1:
        raise CalibrationError("n_boot must be >= 1")
    if not 0.0 < float(max_review_rate) <= 1.0:
        raise CalibrationError("max_review_rate must be in (0, 1]")
    delta_list = [float(item) for item in delta_candidates]
    if not delta_list or any(not math.isfinite(item) or item < 0 for item in delta_list):
        raise CalibrationError("delta_candidates must contain finite values >= 0")
    if not math.isfinite(float(margin)) or float(margin) < 0:
        raise CalibrationError("margin must be finite and >= 0")

    embeddings = embed_manifest(manifest, data_root, embedder)
    calib_pairs = pairs_for_split(
        dict(manifest), "calib", max_impostor_pairs=max_impostor_pairs, seed=seed
    )
    test_pairs = pairs_for_split(
        dict(manifest), "test", max_impostor_pairs=max_impostor_pairs, seed=seed
    )
    calib_genuine = _score_pairs(calib_pairs.genuine, embeddings)
    calib_impostor = _score_pairs(calib_pairs.impostor, embeddings)
    test_genuine = _score_pairs(test_pairs.genuine, embeddings)
    test_impostor = _score_pairs(test_pairs.impostor, embeddings)

    calibration = fit_calibrator(
        [score for _, score in calib_genuine],
        [score for _, score in calib_impostor],
        target_far=target_far,
        delta_candidates=delta_list,
        max_review_rate=max_review_rate,
        bootstrap_seed=seed,
        n_identities=len(manifest["split"]["calib"]),
    )
    tau = calibration.tau
    delta = calibration.delta

    genuine_scores = [score for _, score in test_genuine]
    impostor_scores = [score for _, score in test_impostor]
    confusion = confusion_at_threshold(genuine_scores, impostor_scores, tau)
    far = confusion.far()
    frr = confusion.frr()
    accuracy = accuracy_at_threshold(genuine_scores, impostor_scores, tau)
    auc = roc_auc(genuine_scores, impostor_scores)
    eer = equal_error_rate(genuine_scores, impostor_scores)
    tar_001 = tar_at_far(genuine_scores, impostor_scores, 0.01)
    tar_010 = tar_at_far(genuine_scores, impostor_scores, 0.10)

    ethnicity_by_identity = {
        identity["label"]: str(identity.get("ethnicity") or "unspecified")
        for identity in manifest["identities"]
    }

    pair_rows: list[dict[str, Any]] = []
    false_accepts: list[dict[str, Any]] = []
    false_rejects: list[dict[str, Any]] = []
    reviews: list[dict[str, Any]] = []
    counts = {
        "accepted_genuine": 0,
        "rejected_genuine": 0,
        "review_genuine": 0,
        "accepted_impostor": 0,
        "rejected_impostor": 0,
        "review_impostor": 0,
    }

    def handle(pair: Pair, score: float, genuine: bool) -> None:
        decision = decide_verify(score, tau, delta).decision
        eth_a = ethnicity_by_identity.get(pair.identity_a, "unspecified")
        eth_b = ethnicity_by_identity.get(pair.identity_b, "unspecified")
        row = {
            "pair_id": pair.pair_id,
            "same_identity": genuine,
            "identity_a": pair.identity_a,
            "identity_b": pair.identity_b,
            "ethnicity_a": eth_a,
            "ethnicity_b": eth_b,
            "slice": pair_slice(same_identity=genuine, ethnicity_a=eth_a, ethnicity_b=eth_b),
            "image_a": pair.image_a,
            "image_b": pair.image_b,
            "score": score,
            "decision": decision.value,
            "error_type": "",
        }
        if genuine:
            if decision is Decision.ACCEPT:
                counts["accepted_genuine"] += 1
            elif decision is Decision.REJECT:
                counts["rejected_genuine"] += 1
                row["error_type"] = "FR"
                false_rejects.append({**row, "margin_to_tau": score - tau})
            elif decision is Decision.REVIEW:
                counts["review_genuine"] += 1
                row["error_type"] = "REVIEW"
                reviews.append({**row, "margin_to_tau": score - tau})
            else:
                raise AssertionError(f"unexpected decision for a verification pair: {decision}")
        else:
            if decision is Decision.ACCEPT:
                counts["accepted_impostor"] += 1
                row["error_type"] = "FA"
                false_accepts.append({**row, "margin_to_tau": score - tau})
            elif decision is Decision.REJECT:
                counts["rejected_impostor"] += 1
            elif decision is Decision.REVIEW:
                counts["review_impostor"] += 1
                row["error_type"] = "REVIEW"
                reviews.append({**row, "margin_to_tau": score - tau})
            else:
                raise AssertionError(f"unexpected decision for a verification pair: {decision}")
        pair_rows.append(row)

    for pair, score in test_genuine:
        handle(pair, score, genuine=True)
    for pair, score in test_impostor:
        handle(pair, score, genuine=False)

    total_test_pairs = len(test_genuine) + len(test_impostor)
    auto_genuine = counts["accepted_genuine"] + counts["rejected_genuine"]
    auto_impostor = counts["accepted_impostor"] + counts["rejected_impostor"]
    auto_far = counts["accepted_impostor"] / auto_impostor if auto_impostor else 0.0
    auto_frr = counts["rejected_genuine"] / auto_genuine if auto_genuine else 0.0
    review_rate = len(reviews) / total_test_pairs if total_test_pairs else 0.0

    bootstrap = cluster_bootstrap(
        [(pair.identity_a, score) for pair, score in test_genuine],
        [(pair.identity_a, pair.identity_b, score) for pair, score in test_impostor],
        tau,
        n_boot=n_boot,
        seed=seed,
    )

    slices = summarize_slices(pair_rows, tau) if include_slices else None
    identification_full = (
        evaluate_identification(manifest, embeddings, tau=tau, delta=delta, margin=float(margin))
        if include_identification
        else None
    )

    model_meta = dict(embedder.meta())
    model_meta["is_stub"] = getattr(embedder, "model_id", None) == "stub"
    now = created_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if run_id is None:
        run_id = "run_" + datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    dataset_hash = manifest.get("manifest_sha256") or manifest_sha256(manifest)

    test_section = {
        "identities": len(manifest["split"]["test"]),
        "pairs": {"genuine": len(test_genuine), "impostor": len(test_impostor)},
        "thresholds": {
            "tau": tau,
            "tau_hi": calibration.tau_hi,
            "tau_lo": calibration.tau_lo,
            "delta": delta,
        },
        "threshold_metrics": {
            "far": far,
            "frr": frr,
            "accuracy": accuracy,
            "confusion": asdict(confusion),
            "note": "accept iff score >= tau; review pairs count as not accepted (conservative)",
        },
        "auc": auc,
        "eer": eer,
        "tar_at_far": {"0.01": tar_001.to_dict(), "0.10": tar_010.to_dict()},
        "gray_zone": {
            "review_pairs": len(reviews),
            "review_rate": review_rate,
            "auto_coverage": 1.0 - review_rate,
            "auto_far": auto_far,
            "auto_frr": auto_frr,
            **counts,
        },
        "bootstrap": bootstrap.to_dict(),
    }
    metrics: dict[str, Any] = {
        "schema_version": "1.1",
        "run_id": run_id,
        "created_at": now,
        "git_commit": git_commit,
        "protocol": "verification",
        "stub": bool(model_meta["is_stub"]),
        "model": model_meta,
        "dataset": {
            "dataset_id": manifest["dataset_id"],
            "manifest_sha256": dataset_hash,
            "source": manifest.get("source", {}),
            "selection": manifest.get("selection", {}),
        },
        "pair_protocol": {
            "calib_genuine": len(calib_genuine),
            "calib_impostor": len(calib_impostor),
            "test_genuine": len(test_genuine),
            "test_impostor_used": len(test_impostor),
            "test_impostor_total": test_pairs.impostor_total,
            "impostor_sampled": test_pairs.impostor_sampled,
            "max_impostor_pairs": max_impostor_pairs,
            "seed": int(seed),
        },
        "calibration": calibration.to_dict(),
        "test": test_section,
        "error_summary": {
            "false_accepts": len(false_accepts),
            "false_rejects": len(false_rejects),
            "review_pairs": len(reviews),
        },
        "artifacts": {
            "run": "run.json",
            "calibration": "calibration.json",
            "metrics": "metrics.json",
            "pairs": "pairs.csv",
            "errors": "errors.json",
            "report": "report.md",
            **({"slices": "slices.json"} if slices is not None else {}),
            **(
                {"identification": "identification.json"} if identification_full is not None else {}
            ),
        },
    }
    if slices is not None:
        metrics["slices"] = slices
    if identification_full is not None:
        metrics["identification"] = {
            key: value for key, value in identification_full.items() if key != "errors"
        }

    resolved_root = str(Path(data_root).resolve())
    run_meta = {
        "run_id": run_id,
        "created_at": now,
        "git_commit": git_commit,
        "protocol": "verification",
        "dataset_id": manifest["dataset_id"],
        "manifest_sha256": dataset_hash,
        "data_root": resolved_root,
        "manifest_path": manifest_path,
        "model": model_meta,
        "config": {
            "target_far": float(target_far),
            "delta_candidates": delta_list,
            "max_review_rate": float(max_review_rate),
            "seed": int(seed),
            "n_boot": int(n_boot),
            "max_impostor_pairs": max_impostor_pairs,
            "include_slices": bool(include_slices),
            "include_identification": bool(include_identification),
            "margin": float(margin),
        },
    }

    write_verification_artifacts(
        out_dir,
        run_meta,
        calibration,
        metrics,
        pair_rows,
        false_accepts,
        false_rejects,
        reviews,
        embeddings=embeddings,
        slices=slices,
        identification=identification_full,
    )
    return metrics
