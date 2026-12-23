"""Dataset manifest construction, validation and hashing.

The manifest is the contract between synthetic-data generation and evaluation.
It records the identity-level split, image hashes, counts and provenance, and
is locked by a SHA256 digest (excluding the digest field itself).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from ..domain.splits import DatasetSplitError, assert_no_identity_overlap

SCHEMA_VERSION = "1.0"
ALLOWED_SPLITS = ("calib", "test", "unknown")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ManifestError(ValueError):
    """Raised when a manifest violates the dataset contract."""


def canonical_json(payload: Any) -> str:
    return json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def manifest_sha256(manifest: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in manifest.items() if key != "manifest_sha256"}
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def compute_counts(identities: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    id_counts = {split: 0 for split in ALLOWED_SPLITS}
    image_counts = {split: 0 for split in ALLOWED_SPLITS}
    for identity in identities:
        split = identity["split"]
        id_counts[split] += 1
        image_counts[split] += len(identity["images"])
    return {
        "identities_total": sum(id_counts.values()),
        "calib_identities": id_counts["calib"],
        "test_identities": id_counts["test"],
        "unknown_identities": id_counts["unknown"],
        "images_total": sum(image_counts.values()),
        "calib_images": image_counts["calib"],
        "test_images": image_counts["test"],
        "unknown_images": image_counts["unknown"],
    }


def _require_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"{field} must be a non-empty string")
    return value


def _validate_rel_path(rel_path: Any, image_id: str) -> str:
    value = _require_str(rel_path, f"image {image_id} rel_path")
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or ".." in path.parts:
        raise ManifestError(f"image {image_id} rel_path must be relative and must not contain '..'")
    return value


def validate_manifest(manifest: Mapping[str, Any]) -> None:
    if not isinstance(manifest, Mapping):
        raise ManifestError("manifest must be a mapping")
    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise ManifestError(f"unsupported schema_version: {manifest.get('schema_version')!r}")
    _require_str(manifest.get("dataset_id"), "dataset_id")
    _require_str(manifest.get("name"), "name")
    _require_str(manifest.get("preset"), "preset")
    if not isinstance(manifest.get("seed"), int) or isinstance(manifest.get("seed"), bool):
        raise ManifestError("seed must be an int")
    if not isinstance(manifest.get("source"), Mapping):
        raise ManifestError("source must be an object")
    if not isinstance(manifest.get("selection"), Mapping):
        raise ManifestError("selection must be an object")

    identities = manifest.get("identities")
    if not isinstance(identities, list) or not identities:
        raise ManifestError("identities must be a non-empty list")

    split_payload = manifest.get("split")
    if not isinstance(split_payload, Mapping):
        raise ManifestError("split must be an object")
    for split in ALLOWED_SPLITS:
        value = split_payload.get(split)
        if not isinstance(value, list):
            raise ManifestError(f"split.{split} must be a list")

    seen_labels: set[str] = set()
    seen_image_ids: set[str] = set()
    seen_paths: set[str] = set()
    actual: dict[str, list[str]] = {split: [] for split in ALLOWED_SPLITS}

    for index, identity in enumerate(identities):
        prefix = f"identities[{index}]"
        if not isinstance(identity, Mapping):
            raise ManifestError(f"{prefix} must be an object")
        label = _require_str(identity.get("label"), f"{prefix}.label")
        if label in seen_labels:
            raise ManifestError(f"duplicate identity label: {label}")
        seen_labels.add(label)
        split = identity.get("split")
        if split not in ALLOWED_SPLITS:
            raise ManifestError(f"{prefix}.split must be one of {ALLOWED_SPLITS}, got {split!r}")
        actual[split].append(label)
        if "ethnicity" in identity:
            ethnicity = identity["ethnicity"]
            if not isinstance(ethnicity, str) or not ethnicity.strip():
                raise ManifestError(f"{prefix}.ethnicity must be a non-empty string when present")

        images = identity.get("images")
        if not isinstance(images, list) or not images:
            raise ManifestError(f"{prefix}.images must be a non-empty list")
        for image_index, image in enumerate(images):
            image_prefix = f"{prefix}.images[{image_index}]"
            if not isinstance(image, Mapping):
                raise ManifestError(f"{image_prefix} must be an object")
            image_id = _require_str(image.get("image_id"), f"{image_prefix}.image_id")
            if image_id in seen_image_ids:
                raise ManifestError(f"duplicate image_id: {image_id}")
            seen_image_ids.add(image_id)
            rel_path = _validate_rel_path(image.get("rel_path"), image_id)
            if rel_path in seen_paths:
                raise ManifestError(f"duplicate rel_path: {rel_path}")
            seen_paths.add(rel_path)
            digest = image.get("sha256")
            if not isinstance(digest, str) or not _SHA256_RE.match(digest):
                raise ManifestError(f"{image_prefix}.sha256 must be 64 lowercase hex characters")
            for field in ("width", "height"):
                value = image.get(field)
                if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                    raise ManifestError(f"{image_prefix}.{field} must be a positive int")

    for split in ALLOWED_SPLITS:
        declared = split_payload[split]
        if len(set(declared)) != len(declared):
            raise ManifestError(f"split.{split} contains duplicate labels")
        if sorted(declared) != sorted(actual[split]):
            raise ManifestError(
                f"split.{split} does not match identities (declared={sorted(declared)}, "
                f"actual={sorted(actual[split])})"
            )

    try:
        assert_no_identity_overlap(
            split_payload["calib"], split_payload["test"], split_payload["unknown"]
        )
    except DatasetSplitError as exc:
        raise ManifestError(str(exc)) from exc

    expected_counts = compute_counts(identities)
    declared_counts = manifest.get("counts")
    if declared_counts is not None:
        if declared_counts != expected_counts:
            raise ManifestError(
                f"counts mismatch: declared={declared_counts}, expected={expected_counts}"
            )

    if "manifest_sha256" in manifest:
        declared_hash = manifest["manifest_sha256"]
        actual_hash = manifest_sha256(manifest)
        if declared_hash != actual_hash:
            raise ManifestError("manifest_sha256 does not match the manifest content")


def build_manifest(
    *,
    dataset_id: str,
    name: str,
    preset: str,
    seed: int,
    source: Mapping[str, Any],
    selection: Mapping[str, Any],
    identities: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Assemble, validate and hash a manifest from identity records."""

    split: dict[str, list[str]] = {key: [] for key in ALLOWED_SPLITS}
    for identity in identities:
        split[identity["split"]].append(identity["label"])
    for key in split:
        split[key] = sorted(split[key])

    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "dataset_id": dataset_id,
        "name": name,
        "preset": preset,
        "seed": int(seed),
        "source": dict(source),
        "selection": dict(selection),
        "identities": [dict(identity) for identity in identities],
        "split": split,
        "counts": compute_counts(identities),
    }
    validate_manifest(manifest)
    manifest["manifest_sha256"] = manifest_sha256(manifest)
    return manifest


def save_manifest(path: str | Path, manifest: Mapping[str, Any]) -> Path:
    target = Path(path)
    validate_manifest(manifest)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def load_manifest(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"cannot read manifest {source}: {exc}") from exc
    validate_manifest(payload)
    return payload
