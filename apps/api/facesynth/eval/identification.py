"""Open-set 1:N identification evaluation.

Protocol (documented in the report):

* gallery  = one enrolment image for every *known* identity (calib + test splits)
* probes   = the remaining images of test-split identities (known probes)
             plus every image of unknown-split identities (unknown probes)
* decision = ``decide_identify`` with the threshold ``tau`` / gray zone ``delta``
             frozen from the verification calibration and a ``margin`` on
             top1 - top2
* metrics  = closed-set Rank-1 / Rank-5, known identification / misidentification
             / review rates, unknown false-identify / review rates
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..domain.decision import Decision, decide_identify
from ..domain.metrics import rank_k_accuracy


def _normalize(vector: Sequence[float]) -> list[float]:
    length = sum(float(value) * float(value) for value in vector) ** 0.5
    if length == 0.0:
        raise ValueError("zero vector in embeddings")
    return [float(value) / length for value in vector]


def _score_probes(
    probe_vectors: Sequence[Sequence[float]], gallery_vectors: Sequence[Sequence[float]]
) -> list[list[float]]:
    """Cosine similarity matrix (probes x gallery); vectors are L2-normalised."""

    if not probe_vectors:
        return []
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy is a declared dependency
        np = None  # type: ignore[assignment]
    if np is not None:
        probes = np.asarray(probe_vectors, dtype=np.float32)
        gallery = np.asarray(gallery_vectors, dtype=np.float32)
        if probes.shape[1] != gallery.shape[1]:
            raise ValueError(
                f"embedding dims differ: probes {probes.shape[1]} vs gallery {gallery.shape[1]}"
            )
        return (probes @ gallery.T).tolist()
    return [
        [sum(a * b for a, b in zip(p, g, strict=True)) for g in gallery_vectors]
        for p in probe_vectors
    ]


def evaluate_identification(
    manifest: Mapping[str, Any],
    embeddings: Mapping[str, Sequence[float]],
    *,
    tau: float,
    delta: float,
    margin: float,
    top_k: int = 5,
    max_errors: int = 200,
) -> dict[str, Any]:
    identities = list(manifest["identities"])
    known = [item for item in identities if item["split"] in ("calib", "test")]
    if not known:
        raise ValueError("identification needs at least one known identity (calib or test)")

    gallery_labels: list[str] = []
    gallery_image_ids: list[str] = []
    enrolled: set[str] = set()
    for identity in sorted(known, key=lambda item: item["label"]):
        images = sorted(
            identity["images"], key=lambda image: (image.get("index", 0), image["image_id"])
        )
        first = images[0]
        gallery_labels.append(identity["label"])
        gallery_image_ids.append(first["image_id"])
        enrolled.add(first["image_id"])

    gallery_vectors = [_normalize(embeddings[image_id]) for image_id in gallery_image_ids]

    probes: list[dict[str, Any]] = []
    for identity in sorted(identities, key=lambda item: item["label"]):
        split = identity["split"]
        ethnicity = identity.get("ethnicity", "unspecified")
        if split == "test":
            for image in identity["images"]:
                if image["image_id"] in enrolled:
                    continue
                probes.append(
                    {
                        "image_id": image["image_id"],
                        "true_identity": identity["label"],
                        "known": True,
                        "split": split,
                        "ethnicity": ethnicity,
                    }
                )
        elif split == "unknown":
            for image in identity["images"]:
                probes.append(
                    {
                        "image_id": image["image_id"],
                        "true_identity": identity["label"],
                        "known": False,
                        "split": split,
                        "ethnicity": ethnicity,
                    }
                )

    counts = {
        "known_probes": 0,
        "known_identified_correct": 0,
        "known_identified_wrong": 0,
        "known_review": 0,
        "known_not_identified": 0,
        "unknown_probes": 0,
        "unknown_false_identify": 0,
        "unknown_review": 0,
        "unknown_not_identified": 0,
    }
    ranked_predictions_all: list[list[str]] = []
    true_all: list[str] = []
    ranked_predictions_known: list[list[str]] = []
    true_known: list[str] = []
    errors: list[dict[str, Any]] = []

    if probes:
        probe_vectors = [_normalize(embeddings[probe["image_id"]]) for probe in probes]
        matrix = _score_probes(probe_vectors, gallery_vectors)
    else:
        matrix = []

    for probe, row in zip(probes, matrix, strict=True):
        scores = list(zip(gallery_labels, row, strict=True))
        ranked = sorted(scores, key=lambda item: (-item[1], item[0]))
        top_label, top1 = ranked[0]
        top2 = ranked[1][1] if len(ranked) > 1 else None
        gap = top1 - top2 if top2 is not None else float("inf")
        decision = decide_identify(scores, tau, delta, margin, top_k=top_k)
        ranked_labels = [label for label, _score in ranked[: max(top_k, 1)]]

        if probe["known"]:
            counts["known_probes"] += 1
            ranked_predictions_all.append(ranked_labels)
            true_all.append(probe["true_identity"])
            ranked_predictions_known.append(ranked_labels)
            true_known.append(probe["true_identity"])
            if decision.decision is Decision.IDENTIFIED:
                if decision.label == probe["true_identity"]:
                    counts["known_identified_correct"] += 1
                else:
                    counts["known_identified_wrong"] += 1
            elif decision.decision is Decision.REVIEW:
                counts["known_review"] += 1
            else:
                counts["known_not_identified"] += 1
        else:
            counts["unknown_probes"] += 1
            if decision.decision is Decision.IDENTIFIED:
                counts["unknown_false_identify"] += 1
            elif decision.decision is Decision.REVIEW:
                counts["unknown_review"] += 1
            else:
                counts["unknown_not_identified"] += 1

        is_error = (probe["known"] and decision.label != probe["true_identity"]) or (
            not probe["known"] and decision.decision is Decision.IDENTIFIED
        )
        if is_error and len(errors) < max_errors:
            errors.append(
                {
                    **probe,
                    "decision": decision.decision.value,
                    "predicted_label": decision.label,
                    "top1_label": top_label,
                    "top1": top1,
                    "top2": top2,
                    "gap": gap,
                    "reason_codes": list(decision.reason_codes),
                }
            )

    def _rate(numerator: int, denominator: int) -> float | None:
        return numerator / denominator if denominator else None

    known_probes = counts["known_probes"]
    unknown_probes = counts["unknown_probes"]
    open_set_probes = known_probes + unknown_probes
    metrics: dict[str, Any] = {
        "closed_set_rank1": rank_k_accuracy(ranked_predictions_known, true_known, k=1)
        if known_probes
        else None,
        f"closed_set_rank{top_k}": rank_k_accuracy(ranked_predictions_known, true_known, k=top_k)
        if known_probes
        else None,
        "known_identification_rate": _rate(counts["known_identified_correct"], known_probes),
        "known_misidentification_rate": _rate(counts["known_identified_wrong"], known_probes),
        "known_review_rate": _rate(counts["known_review"], known_probes),
        "known_not_identified_rate": _rate(counts["known_not_identified"], known_probes),
        "unknown_false_identify_rate": _rate(counts["unknown_false_identify"], unknown_probes),
        "unknown_review_rate": _rate(counts["unknown_review"], unknown_probes),
        "unknown_not_identified_rate": _rate(counts["unknown_not_identified"], unknown_probes),
        "open_set_accuracy": _rate(counts["known_identified_correct"], open_set_probes),
    }

    return {
        "protocol": "identification",
        "thresholds": {"tau": tau, "tau_lo": tau - delta, "delta": delta, "margin": margin},
        "gallery": {
            "identities": len(gallery_labels),
            "images": len(gallery_image_ids),
            "rule": "first image (by index) of every known identity (calib + test splits)",
        },
        "probes": {"known": known_probes, "unknown": unknown_probes},
        "counts": counts,
        "metrics": metrics,
        "errors": errors,
    }
