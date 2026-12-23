"""Build FaceSynth manifests from public datasets (including Asian face sources).

Adapters:

* ``synthfaces_tar``   - SynthFaces Hugging Face snapshot (labels.jsonl + tar shards)
* ``identity_folder``  - one folder per identity (LFW, DigiFace-1M, CASIA-FaceV5, ...)
* ``casia_hf_folder``  - Cleaned_Augmented_CASIA_FaceV5 mirror, base images only
* ``rfw_dir``          - RFW ``test/data/<Group>/<identity>/*.jpg`` layout

Every adapter produces the same manifest contract: identity-level split,
deterministic sampling, sha256 per image, and an ``ethnicity`` field per
identity so downstream evaluation can slice metrics by ethnic group.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import shutil
import tarfile
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from ..domain.splits import split_by_identity
from .manifest import build_manifest, save_manifest
from .registry import (
    ETHNICITY_UNSPECIFIED,
    DatasetSpec,
    get_spec,
    list_specs,
    normalize_ethnicity,
)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".ppm", ".pgm"}

# Default ethnicity for real datasets whose group membership is implied by the source.
DEFAULT_ETHNICITY: dict[str, str] = {
    "casia_facev5": "asian",
    "casia_facev5_hf": "asian",
    "casia_webface": "asian",
    "asian_celeb": "asian",
    "digiface": ETHNICITY_UNSPECIFIED,
}

FAIRFACE_RACE_BY_INDEX = {
    0: "White",
    1: "Black",
    2: "Latino_Hispanic",
    3: "East Asian",
    4: "Southeast Asian",
    5: "Indian",
    6: "Middle Eastern",
}


class DatasetImportError(ValueError):
    """Raised when a local dataset cannot be turned into a valid manifest."""


@dataclass(frozen=True)
class ImportResult:
    manifest: dict[str, Any]
    manifest_path: Path
    data_root: Path

    def summary(self) -> str:
        counts = self.manifest["counts"]
        lines = [
            f"dataset: {self.manifest['dataset_id']} ({self.manifest['preset']})",
            f"manifest: {self.manifest_path}",
            f"data root: {self.data_root}",
            f"identities: {counts['identities_total']} (calib {counts['calib_identities']}, "
            f"test {counts['test_identities']}, unknown {counts['unknown_identities']})",
            f"images: {counts['images_total']}",
            f"manifest_sha256: {self.manifest['manifest_sha256']}",
        ]
        return "\n".join(lines)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _probe_image(path: Path) -> tuple[int, int]:
    try:
        with Image.open(path) as image:
            width, height = image.size
    except OSError as exc:
        raise DatasetImportError(f"cannot read image {path}: {exc}") from exc
    if width <= 0 or height <= 0:
        raise DatasetImportError(f"image has non-positive size: {path}")
    return int(width), int(height)


def _sanitize(label: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in label.strip())
    if not cleaned:
        raise DatasetImportError(f"identity label {label!r} becomes empty after sanitising")
    return cleaned


def _select_identities(
    eligible: Sequence[str],
    *,
    n_known: int,
    n_unknown: int,
    calib_ratio: float,
    seed: int,
) -> tuple[list[tuple[str, str]], dict[str, list[str]]]:
    """Deterministically pick identities and assign calib/test/unknown splits."""

    if n_known < 2:
        raise DatasetImportError("n_known must be >= 2 so calib and test splits can both exist")
    if n_unknown < 0:
        raise DatasetImportError("n_unknown must be >= 0")
    total = n_known + n_unknown
    pool = sorted(set(eligible))
    if len(pool) < total:
        raise DatasetImportError(
            f"only {len(pool)} eligible identities with enough images, need {total}"
        )
    rng = random.Random(seed)
    rng.shuffle(pool)
    known = pool[:n_known]
    unknown = pool[n_known:total]
    split = split_by_identity(known, calib_ratio=calib_ratio, seed=seed)
    assignment: list[tuple[str, str]] = [(label, "calib") for label in split.calib_ids]
    assignment.extend((label, "test") for label in split.test_ids)
    assignment.extend((label, "unknown") for label in unknown)
    assignment.sort(key=lambda item: item[0])
    return assignment, split.as_dict()


def _build_identity(
    *,
    label: str,
    split: str,
    ethnicity: str,
    images: list[tuple[Path, str, int]],
) -> dict[str, Any]:
    """images: list of (absolute path, manifest rel_path, index), already limited."""

    records: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    for abs_path, rel_path, index in images:
        if rel_path in seen_paths:
            raise DatasetImportError(f"duplicate image path in identity {label}: {rel_path}")
        seen_paths.add(rel_path)
        width, height = _probe_image(abs_path)
        records.append(
            {
                "image_id": f"{label}_{index:02d}",
                "index": index,
                "rel_path": rel_path,
                "sha256": _sha256_file(abs_path),
                "width": width,
                "height": height,
            }
        )
    return {"label": label, "split": split, "ethnicity": ethnicity, "images": records}


def _finalize(
    *,
    spec: DatasetSpec,
    preset: str,
    seed: int,
    dataset_id: str,
    selection: Mapping[str, Any],
    identities: list[dict[str, Any]],
    out_dir: Path,
    data_root: Path | None = None,
) -> ImportResult:
    manifest = build_manifest(
        dataset_id=dataset_id,
        name=f"{spec.name} — {preset}",
        preset=preset,
        seed=seed,
        source={
            "key": spec.key,
            "name": spec.name,
            "kind": spec.kind,
            "real_faces": spec.real_faces,
            "license": spec.license,
            "license_note": spec.license_note,
            "url": spec.url,
            "citation": spec.citation,
        },
        selection=dict(selection),
        identities=identities,
    )
    manifest_path = save_manifest(out_dir / "manifest.json", manifest)
    return ImportResult(
        manifest=manifest,
        manifest_path=manifest_path,
        data_root=data_root if data_root is not None else out_dir,
    )


def _resolve_params(
    spec: DatasetSpec, preset: str | None, overrides: Mapping[str, Any] | None
) -> tuple[str, dict[str, Any]]:
    if preset is None:
        if not spec.presets:
            raise DatasetImportError(f"source {spec.key!r} has no presets")
        preset = next(iter(spec.presets))
    if preset not in spec.presets:
        known = ", ".join(spec.presets) or "(none)"
        raise DatasetImportError(f"unknown preset {preset!r} for {spec.key}; available: {known}")
    params = dict(spec.presets[preset])
    if overrides:
        params.update(overrides)
    return preset, params


# ---------------------------------------------------------------------------
# Adapter: SynthFaces (Hugging Face snapshot: labels.jsonl + data/*.tar)
# ---------------------------------------------------------------------------


def _race_name_from_record(record: Mapping[str, Any]) -> str | None:
    name = record.get("race_name")
    if isinstance(name, str) and name.strip():
        return name.strip()
    race = record.get("race")
    if isinstance(race, int) and not isinstance(race, bool):
        return FAIRFACE_RACE_BY_INDEX.get(race)
    if isinstance(race, str) and race.strip():
        return race.strip()
    return None


def _load_synthfaces_labels(root: Path) -> dict[str, str]:
    """Return identity -> race name from labels.jsonl, or from tar JSON members."""

    labels_file = root / "labels.jsonl"
    if labels_file.is_file():
        mapping: dict[str, str] = {}
        with labels_file.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise DatasetImportError(
                        f"labels.jsonl line {line_no} is not valid JSON: {exc}"
                    ) from exc
                identity = str(record.get("identity", "")).strip()
                race = _race_name_from_record(record)
                if identity and race:
                    mapping[identity] = race
        if mapping:
            return mapping

    tars = sorted(root.glob("*.tar")) + sorted((root / "data").glob("*.tar"))
    if not tars:
        raise DatasetImportError(f"no labels.jsonl and no data/*.tar shards found under {root}")
    mapping = {}
    for tar_path in tars:
        with tarfile.open(tar_path, "r:*") as archive:
            for member in archive.getmembers():
                if not member.isfile() or not member.name.endswith(".json"):
                    continue
                if member.size > 1 << 20:
                    continue
                extracted = archive.extractfile(member)
                if extracted is None:
                    continue
                try:
                    record = json.loads(extracted.read().decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                identity = str(record.get("identity", "")).strip()
                race = _race_name_from_record(record)
                if identity and race:
                    mapping.setdefault(identity, race)
    if not mapping:
        raise DatasetImportError(
            "could not find per-identity race labels in labels.jsonl or tar JSON members"
        )
    return mapping


def _identity_from_member(basename: str) -> str:
    stem = basename.rsplit(".", 1)[0]
    if "_" in stem:
        head, tail = stem.rsplit("_", 1)
        if tail.isdigit() and head:
            return head
    return stem


def _index_synthfaces_tars(root: Path) -> dict[str, list[tuple[Path, str]]]:
    tars = sorted(root.glob("*.tar")) + sorted((root / "data").glob("*.tar"))
    index: dict[str, list[tuple[Path, str]]] = defaultdict(list)
    for tar_path in tars:
        with tarfile.open(tar_path, "r:*") as archive:
            for member in archive.getmembers():
                if not member.isfile():
                    continue
                suffix = Path(member.name).suffix.lower()
                if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
                    continue
                identity = _identity_from_member(Path(member.name).name)
                index[identity].append((tar_path, member.name))
    return index


def _import_synthfaces(
    spec: DatasetSpec, root: Path, out_dir: Path, preset: str, params: dict[str, Any], seed: int
) -> ImportResult:
    n_known = int(params["n_known"])
    n_unknown = int(params["n_unknown"])
    images_per_identity = int(params["images_per_identity"])
    calib_ratio = float(params.get("calib_ratio", 0.70))
    allowed_races = params.get("races")
    allowed = {str(race).strip() for race in allowed_races} if allowed_races else None

    if not root.is_dir():
        raise DatasetImportError(f"SynthFaces root does not exist: {root}")
    identity_race = _load_synthfaces_labels(root)
    index = _index_synthfaces_tars(root)
    if not index:
        raise DatasetImportError(f"no tar shards with images under {root}")

    eligible: list[str] = []
    for identity, members in index.items():
        if len(members) < images_per_identity:
            continue
        race = identity_race.get(identity)
        if race is None:
            continue
        if allowed is not None and race not in allowed:
            continue
        eligible.append(identity)

    assignment, _ = _select_identities(
        eligible,
        n_known=n_known,
        n_unknown=n_unknown,
        calib_ratio=calib_ratio,
        seed=seed,
    )

    extracted_dir = out_dir / "images"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    identities: list[dict[str, Any]] = []
    for identity, split in assignment:
        label = _sanitize(f"sf_{identity}")
        race = identity_race[identity]
        members = sorted(index[identity], key=lambda item: item[1])
        if len(members) > images_per_identity:
            # Deterministic, evenly spaced subset when an identity has extra images.
            step = len(members) / images_per_identity
            members = [members[int(i * step)] for i in range(images_per_identity)]
        target_dir = extracted_dir / label
        target_dir.mkdir(parents=True, exist_ok=True)
        image_entries: list[tuple[Path, str, int]] = []
        for image_index, (tar_path, member_name) in enumerate(members):
            suffix = Path(member_name).suffix.lower()
            target = target_dir / f"{image_index:02d}{suffix}"
            with tarfile.open(tar_path, "r:*") as archive:
                source = archive.extractfile(member_name)
                if source is None:
                    raise DatasetImportError(f"cannot extract {member_name} from {tar_path}")
                with target.open("wb") as sink:
                    shutil.copyfileobj(source, sink)
            rel_path = target.relative_to(out_dir).as_posix()
            image_entries.append((target, rel_path, image_index))
        identities.append(
            _build_identity(
                label=label, split=split, ethnicity=normalize_ethnicity(race), images=image_entries
            )
        )

    selection = {
        "preset": preset,
        "n_known": n_known,
        "n_unknown": n_unknown,
        "images_per_identity": images_per_identity,
        "calib_ratio": calib_ratio,
        "races": sorted(allowed) if allowed else "all",
        "split": "identity-level",
        "note": (
            "Selected images are extracted from SynthFaces tar shards; ethnicity comes from "
            "the published per-identity race label (East Asian / Southeast Asian / Indian -> "
            "asian, others -> non_asian)."
        ),
    }
    return _finalize(
        spec=spec,
        preset=preset,
        seed=seed,
        dataset_id=f"{preset}-v1",
        selection=selection,
        identities=identities,
        out_dir=out_dir,
    )


# ---------------------------------------------------------------------------
# Adapter: one folder per identity
# ---------------------------------------------------------------------------


def _collect_image_files(directory: Path) -> list[Path]:
    files = [
        path
        for path in sorted(directory.rglob("*"))
        if path.is_file() and path.suffix.lower() in IMAGE_EXTS
    ]
    return files


def _import_identity_folder(
    spec: DatasetSpec,
    root: Path,
    out_dir: Path,
    preset: str,
    params: dict[str, Any],
    seed: int,
) -> ImportResult:
    n_known = int(params["n_known"])
    n_unknown = int(params["n_unknown"])
    images_per_identity = int(params["images_per_identity"])
    calib_ratio = float(params.get("calib_ratio", 0.70))
    ethnicity = DEFAULT_ETHNICITY.get(spec.key, ETHNICITY_UNSPECIFIED)

    if not root.is_dir():
        raise DatasetImportError(f"dataset root does not exist: {root}")
    folders: dict[str, list[Path]] = {}
    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        images = _collect_image_files(child)
        if len(images) >= images_per_identity:
            folders[child.name] = images

    assignment, _ = _select_identities(
        list(folders),
        n_known=n_known,
        n_unknown=n_unknown,
        calib_ratio=calib_ratio,
        seed=seed,
    )
    prefix = {"casia_facev5": "cfv5", "casia_webface": "cweb", "asian_celeb": "aceleb"}.get(
        spec.key, spec.key
    )
    identities: list[dict[str, Any]] = []
    for identity, split in assignment:
        label = _sanitize(f"{prefix}_{identity}")
        paths = folders[identity][:images_per_identity]
        image_entries: list[tuple[Path, str, int]] = []
        for index, path in enumerate(paths):
            rel = path.relative_to(root).as_posix()
            image_entries.append((path, rel, index))
        identities.append(
            _build_identity(label=label, split=split, ethnicity=ethnicity, images=image_entries)
        )

    selection = {
        "preset": preset,
        "n_known": n_known,
        "n_unknown": n_unknown,
        "images_per_identity": images_per_identity,
        "calib_ratio": calib_ratio,
        "split": "identity-level",
        "ethnicity_assigned": ethnicity,
        "note": (
            "Manifest references the original files relative to the dataset root "
            "(--data-root); nothing is copied."
        ),
    }
    return _finalize(
        spec=spec,
        preset=preset,
        seed=seed,
        dataset_id=f"{preset}-v1",
        selection=selection,
        identities=identities,
        out_dir=out_dir,
        data_root=root,
    )


# ---------------------------------------------------------------------------
# Adapter: Cleaned_Augmented_CASIA_FaceV5 (Hugging Face, 112x112, folder per identity)
# ---------------------------------------------------------------------------

_BASE_IMAGE_RE = re.compile(r"^\d+_(\d+)\.(?:jpg|jpeg|png)$", re.IGNORECASE)


def _resolve_casia_hf_base(root: Path) -> Path:
    candidates = [
        root,
        root / "Cleaned_CASIA_FaceV5",
        root / "Cleaned_Augmented_CASIA_FaceV5",
        root / "archive",
    ]
    for candidate in candidates:
        if not candidate.is_dir():
            continue
        numeric = [
            child for child in candidate.iterdir() if child.is_dir() and child.name.isdigit()
        ]
        if len(numeric) >= 2:
            return candidate
    raise DatasetImportError(f"cannot locate <000..499>/ identity folders under {root}")


def _import_casia_hf(
    spec: DatasetSpec,
    root: Path,
    out_dir: Path,
    preset: str,
    params: dict[str, Any],
    seed: int,
) -> ImportResult:
    """Import the Hugging Face CASIA-FaceV5 mirror using only base images.

    The mirror stores 5 base images per identity (``000_0.jpg`` .. ``000_4.jpg``)
    plus augmented copies (``000_0_blured.jpg``, flips, rotations, ...). Using the
    augmented copies as independent probes would create near-duplicate genuine
    pairs and inflate FRR/TAR, so only ``<folder>_<k>.<ext>`` files are selected.
    """

    n_known = int(params["n_known"])
    n_unknown = int(params["n_unknown"])
    images_per_identity = int(params["images_per_identity"])
    calib_ratio = float(params.get("calib_ratio", 0.70))
    if not root.is_dir():
        raise DatasetImportError(f"dataset root does not exist: {root}")
    base = _resolve_casia_hf_base(root)

    folders: dict[str, list[Path]] = {}
    skipped_augmented = 0
    for child in sorted(base.iterdir()):
        if not child.is_dir():
            continue
        base_images: list[Path] = []
        for path in sorted(child.iterdir()):
            if not path.is_file():
                continue
            match = _BASE_IMAGE_RE.match(path.name)
            if match:
                base_images.append(path)
            elif path.suffix.lower() in IMAGE_EXTS:
                skipped_augmented += 1
        if len(base_images) >= images_per_identity:
            base_images.sort(key=lambda item: int(_BASE_IMAGE_RE.match(item.name).group(1)))  # type: ignore[union-attr]
            folders[child.name] = base_images

    assignment, _ = _select_identities(
        list(folders),
        n_known=n_known,
        n_unknown=n_unknown,
        calib_ratio=calib_ratio,
        seed=seed,
    )
    identities: list[dict[str, Any]] = []
    for identity, split in assignment:
        label = _sanitize(f"cfvhf_{identity}")
        entries: list[tuple[Path, str, int]] = []
        for index, path in enumerate(folders[identity][:images_per_identity]):
            entries.append((path, path.relative_to(root).as_posix(), index))
        identities.append(
            _build_identity(label=label, split=split, ethnicity="asian", images=entries)
        )

    selection = {
        "preset": preset,
        "n_known": n_known,
        "n_unknown": n_unknown,
        "images_per_identity": images_per_identity,
        "calib_ratio": calib_ratio,
        "split": "identity-level",
        "ethnicity_assigned": "asian",
        "augmented_images_excluded": skipped_augmented,
        "note": (
            "Only base images <folder>_<0..4>.* are used; augmented copies "
            "(_blured/_flip/_rotated...) are excluded so near-duplicate augmentations "
            "cannot inflate genuine scores. Real faces: evaluation only, do not redistribute."
        ),
    }
    return _finalize(
        spec=spec,
        preset=preset,
        seed=seed,
        dataset_id=f"{preset}-v1",
        selection=selection,
        identities=identities,
        out_dir=out_dir,
        data_root=root,
    )


# ---------------------------------------------------------------------------
# Adapter: RFW (test/data/<Group>/<identity>/*.jpg)
# ---------------------------------------------------------------------------


def _find_rfw_base(root: Path) -> Path:
    candidates = [root / "test" / "data", root / "data", root]
    for candidate in candidates:
        if candidate.is_dir() and any(child.is_dir() for child in candidate.iterdir()):
            return candidate
    raise DatasetImportError(f"cannot locate RFW image folders under {root}")


def _import_rfw(
    spec: DatasetSpec,
    root: Path,
    out_dir: Path,
    preset: str,
    params: dict[str, Any],
    seed: int,
) -> ImportResult:
    n_known = int(params["n_known"])
    n_unknown = int(params["n_unknown"])
    images_per_identity = int(params["images_per_identity"])
    calib_ratio = float(params.get("calib_ratio", 0.70))
    groups = [str(group) for group in params.get("groups", ["Asian"])]

    if not root.is_dir():
        raise DatasetImportError(f"RFW root does not exist: {root}")
    base = _find_rfw_base(root)

    available_groups = sorted(child.name for child in base.iterdir() if child.is_dir())
    missing = [group for group in groups if group not in available_groups]
    if missing:
        raise DatasetImportError(
            f"RFW groups {missing} not found under {base}; available: {available_groups}"
        )

    pool: dict[str, tuple[str, list[Path]]] = {}
    for group in groups:
        group_dir = base / group
        for identity_dir in sorted(group_dir.iterdir()):
            if not identity_dir.is_dir():
                continue
            images = _collect_image_files(identity_dir)
            if len(images) < images_per_identity:
                continue
            pool[f"{group}/{identity_dir.name}"] = (group, images)

    assignment, _ = _select_identities(
        list(pool),
        n_known=n_known,
        n_unknown=n_unknown,
        calib_ratio=calib_ratio,
        seed=seed,
    )

    identities: list[dict[str, Any]] = []
    for key, split in assignment:
        group, _images = pool[key]
        group_name, identity_name = key.split("/", 1)
        label = _sanitize(f"rfw_{group_name}_{identity_name}")
        image_entries: list[tuple[Path, str, int]] = []
        for index, path in enumerate(_images[:images_per_identity]):
            rel = path.relative_to(root).as_posix()
            image_entries.append((path, rel, index))
        identities.append(
            _build_identity(
                label=label,
                split=split,
                ethnicity=normalize_ethnicity(group),
                images=image_entries,
            )
        )

    selection = {
        "preset": preset,
        "groups": groups,
        "n_known": n_known,
        "n_unknown": n_unknown,
        "images_per_identity": images_per_identity,
        "calib_ratio": calib_ratio,
        "split": "identity-level",
        "note": (
            "RFW is published as a test-only benchmark. FaceSynth splits its identities 70/30 "
            "so the same calibration/freeze/test protocol applies; this deviation must be "
            "stated in the report when numbers are cited."
        ),
    }
    return _finalize(
        spec=spec,
        preset=preset,
        seed=seed,
        dataset_id=f"{preset}-v1",
        selection=selection,
        identities=identities,
        out_dir=out_dir,
        data_root=root,
    )


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------


def import_dataset(
    source: str,
    root: str | Path,
    out_dir: str | Path,
    *,
    preset: str | None = None,
    allow_real_faces: bool = False,
    seed: int = 20261012,
    overrides: Mapping[str, Any] | None = None,
) -> ImportResult:
    spec = get_spec(source)
    if spec.adapter is None:
        raise DatasetImportError(
            f"source {source!r} has no importer (adapter=None): it is registered for "
            "reference / attribute-level use only"
        )
    if spec.real_faces and not allow_real_faces:
        raise DatasetImportError(
            f"source {source!r} contains REAL faces ({spec.license}). Confirm you have "
            "authorisation and pass allow_real_faces=True (CLI: --allow-real-faces)."
        )
    preset, params = _resolve_params(spec, preset, overrides)
    root_path = Path(root)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    if spec.adapter == "synthfaces_tar":
        return _import_synthfaces(spec, root_path, out_path, preset, params, seed)
    if spec.adapter == "identity_folder":
        return _import_identity_folder(spec, root_path, out_path, preset, params, seed)
    if spec.adapter == "casia_hf_folder":
        return _import_casia_hf(spec, root_path, out_path, preset, params, seed)
    if spec.adapter == "rfw_dir":
        return _import_rfw(spec, root_path, out_path, preset, params, seed)
    raise DatasetImportError(f"unsupported adapter {spec.adapter!r}")  # pragma: no cover


def describe_sources() -> list[dict[str, Any]]:
    return [spec.to_dict() for spec in list_specs()]
