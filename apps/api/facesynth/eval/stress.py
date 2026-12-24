"""Stress-factor evaluation under frozen thresholds.

For each degraded probe (see ``dataset.stress``) the probe embedding is matched
against the *original* gallery of the same run:

* genuine score = max cosine against the same identity's images, excluding the
  probe's source image (so the probe cannot trivially match itself);
* top impostor  = max cosine against all other test identities' images;
* decision uses the frozen calibration thresholds: accept if ``score >= tau``,
  review if ``tau_lo <= score < tau``, reject otherwise;
* an impostor accept is counted when ``top_impostor >= tau``.

Nothing is recalibrated here: tau / delta come from the run's calibration set.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any


def _cosine_table(gallery: Any, probe: Any) -> Any:

    return gallery @ probe


def _decide(score: float, tau: float, tau_lo: float) -> str:
    if score >= tau:
        return "ACCEPT"
    if score >= tau_lo:
        return "REVIEW"
    return "REJECT"


def evaluate_stress(
    manifest: Mapping[str, Any],
    embeddings: Mapping[str, Sequence[float]],
    probe_vectors: Mapping[str, Sequence[float]],
    probes: Sequence[Mapping[str, Any]],
    *,
    tau: float,
    delta: float = 0.0,
) -> dict[str, Any]:
    if not probes:
        raise ValueError("no stress probes to evaluate")
    tau_lo = float(tau) - float(delta)

    try:
        import numpy as np
    except ImportError as exc:  # pragma: no cover - numpy is a declared dependency
        raise RuntimeError("numpy is required for stress evaluation") from exc

    gallery_ids: list[str] = []
    gallery_labels: list[str] = []
    per_identity: dict[str, list[str]] = defaultdict(list)
    for identity in manifest["identities"]:
        if identity.get("split") != "test":
            continue
        label = identity["label"]
        for image in sorted(identity["images"], key=lambda item: int(item.get("index", 0))):
            image_id = image["image_id"]
            if image_id not in embeddings:
                continue
            gallery_ids.append(image_id)
            gallery_labels.append(label)
            per_identity[label].append(image_id)
    if not gallery_ids:
        raise ValueError("no test-split embeddings available for stress evaluation")

    matrix = np.asarray([embeddings[image_id] for image_id in gallery_ids], dtype=np.float32)
    label_array = np.asarray(gallery_labels)
    id_array = np.asarray(gallery_ids)

    def score_one(
        vector: Sequence[float], identity: str, source_image: str | None
    ) -> dict[str, Any]:
        probe = np.asarray(vector, dtype=np.float32)
        sims = matrix @ probe
        own_label_mask = label_array == identity
        genuine_mask = own_label_mask
        if source_image is not None:
            keep = own_label_mask & (id_array != source_image)
            if bool(keep.any()):
                genuine_mask = keep
        own_scores = sims[genuine_mask]
        if own_scores.size == 0:
            raise ValueError(f"identity {identity!r} has no gallery image left for scoring")
        genuine = float(own_scores.max())
        # single-template score: similarity to the identity's first remaining original image
        # (mimics a 1:1 gate where each person is enrolled with one photo)
        enrol1 = float(sims[int(np.flatnonzero(genuine_mask)[0])])
        # impostors are *other* identities only (never the probe's own identity, including
        # the source image that was excluded from the genuine set)
        impostor_scores = sims[~own_label_mask]
        top_impostor = float(impostor_scores.max()) if impostor_scores.size else None
        return {
            "genuine": genuine,
            "genuine_enrol1": enrol1,
            "top_impostor": top_impostor,
            "decision": _decide(genuine, tau, tau_lo),
            "decision_enrol1": _decide(enrol1, tau, tau_lo),
        }

    def summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        n = len(rows)
        if n == 0:
            return {
                "n": 0,
                "mean_genuine": None,
                "min_genuine": None,
                "frr_at_tau": None,
                "auto_frr": None,
                "review_rate": None,
                "mean_genuine_enrol1": None,
                "frr_enrol1": None,
                "review_rate_enrol1": None,
                "top_impostor_ge_tau_rate": None,
                "mean_top_impostor": None,
            }
        genuine = [row["genuine"] for row in rows]
        impostor = [row["top_impostor"] for row in rows if row["top_impostor"] is not None]
        accepted = sum(1 for row in rows if row["decision"] == "ACCEPT")
        review = sum(1 for row in rows if row["decision"] == "REVIEW")
        rejected = sum(1 for row in rows if row["decision"] == "REJECT")
        enrol1 = [row["genuine_enrol1"] for row in rows]
        enrol1_review = sum(1 for row in rows if row["decision_enrol1"] == "REVIEW")
        enrol1_reject = sum(1 for row in rows if row["decision_enrol1"] == "REJECT")
        imp_accept = sum(1 for value in impostor if value >= tau)
        return {
            "n": n,
            "mean_genuine": sum(genuine) / n,
            "min_genuine": min(genuine),
            "accepted": accepted,
            "review": review,
            "rejected": rejected,
            "frr_at_tau": (review + rejected) / n,
            "auto_frr": rejected / n,
            "review_rate": review / n,
            "mean_genuine_enrol1": sum(enrol1) / n,
            "frr_enrol1": (enrol1_review + enrol1_reject) / n,
            "review_rate_enrol1": enrol1_review / n,
            "top_impostor_ge_tau_rate": (imp_accept / len(impostor)) if impostor else None,
            "mean_top_impostor": (sum(impostor) / len(impostor)) if impostor else None,
        }

    baseline_rows: list[dict[str, Any]] = []
    factor_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    detail: list[dict[str, Any]] = []

    for probe in probes:
        image_id = probe["image_id"]
        factor = probe["factor"]
        identity = probe["identity"]
        source_image = probe.get("source_image")
        if image_id not in probe_vectors:
            raise KeyError(f"missing probe embedding for {image_id}")
        result = score_one(probe_vectors[image_id], identity, source_image)
        factor_rows[factor].append(result)
        detail.append(
            {
                "image_id": image_id,
                "factor": factor,
                "identity": identity,
                "source_image": source_image,
                **result,
            }
        )
        if source_image and source_image in embeddings:
            baseline_rows.append(score_one(embeddings[source_image], identity, source_image))

    base = summary(baseline_rows)
    factors: dict[str, Any] = {}
    for factor in sorted(factor_rows):
        stats = summary(factor_rows[factor])
        if base["mean_genuine"] is not None and stats["mean_genuine"] is not None:
            stats["mean_genuine_delta"] = stats["mean_genuine"] - base["mean_genuine"]
            stats["mean_genuine_enrol1_delta"] = (
                stats["mean_genuine_enrol1"] - base["mean_genuine_enrol1"]
                if base["mean_genuine_enrol1"] is not None
                else None
            )
        else:
            stats["mean_genuine_delta"] = None
        factors[factor] = stats

    return {
        "tau": float(tau),
        "delta": float(delta),
        "tau_lo": tau_lo,
        "protocol": (
            "degraded probe vs original test-split gallery; gallery excludes the probe's "
            "source image; thresholds frozen from calibration (no recalibration)"
        ),
        "counts": {
            "test_identities": len(per_identity),
            "probes": len(probes),
            "factors": len(factors),
        },
        "baseline": base,
        "factors": factors,
        "probes": detail,
    }


def _fmt(value: Any, spec: str = ".4f", signed: bool = False) -> str:
    if value is None:
        return "-"
    return format(value, ("+" if signed else "") + spec)


def render_stress_table(payload: Mapping[str, Any]) -> list[str]:
    lines = [
        f"stress evaluation (tau={payload['tau']:.6f}, delta={payload['delta']:.4f}, "
        f"tau_lo={payload['tau_lo']:.6f})",
        f"probes: {payload['counts']['probes']} over {payload['counts']['test_identities']} "
        "test identities",
        "gallery = same identity's other original images (max) | enrol1 = 1:1 vs first enrolled image",
        f"{'factor':<10}{'n':>4}{'mean_max':>10}{'d_max':>9}{'FRR@tau':>9}"
        f"{'mean_e1':>10}{'d_e1':>9}{'FRR_e1':>9}{'rev_e1':>8}{'imp>=tau':>10}",
    ]
    base = payload["baseline"]
    if base["n"]:
        lines.append(
            f"{'baseline':<10}{base['n']:>4}{_fmt(base['mean_genuine']):>10}{'0.0000':>9}"
            f"{_fmt(base['frr_at_tau']):>9}{_fmt(base['mean_genuine_enrol1']):>10}{'0.0000':>9}"
            f"{_fmt(base['frr_enrol1']):>9}{_fmt(base['review_rate_enrol1']):>8}"
            f"{_fmt(base['top_impostor_ge_tau_rate']):>10}"
        )
    for factor, stats in payload["factors"].items():
        lines.append(
            f"{factor:<10}{stats['n']:>4}{_fmt(stats['mean_genuine']):>10}"
            f"{_fmt(stats['mean_genuine_delta'], signed=True):>9}"
            f"{_fmt(stats['frr_at_tau']):>9}{_fmt(stats['mean_genuine_enrol1']):>10}"
            f"{_fmt(stats.get('mean_genuine_enrol1_delta'), signed=True):>9}"
            f"{_fmt(stats['frr_enrol1']):>9}{_fmt(stats['review_rate_enrol1']):>8}"
            f"{_fmt(stats['top_impostor_ge_tau_rate']):>10}"
        )
    return lines
