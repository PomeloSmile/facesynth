import io
import json
import re
import tarfile
from pathlib import Path

import pytest
from facesynth.dataset.builders import DatasetImportError, import_dataset
from facesynth.dataset.manifest import load_manifest
from facesynth.eval.runner import run_verification
from PIL import Image


def _image_bytes(color: tuple[int, int, int], fmt: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), color).save(buffer, format=fmt)
    return buffer.getvalue()


def _write(path: Path, color: tuple[int, int, int], fmt: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_image_bytes(color, fmt))


# ---------------------------------------------------------------------------
# SynthFaces fixtures (tiny tar shards shaped like the Hugging Face snapshot)
# ---------------------------------------------------------------------------


def _make_synthfaces(
    root: Path,
    *,
    n_asian: int = 14,
    n_other: int = 3,
    images_per_identity: int = 10,
    with_labels_jsonl: bool = True,
) -> None:
    label_rows = []
    tar_path = root / "data" / "shard-0000.tar"
    tar_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "w") as archive:
        for index in range(n_asian + n_other):
            identity = f"{index:06d}"
            if index < max(1, n_asian // 2):
                race = "East Asian"
            elif index < n_asian:
                race = "Southeast Asian"
            else:
                race = "White"
            for k in range(images_per_identity):
                payload = _image_bytes((20 + index, 30 + k, 200 - index))
                info = tarfile.TarInfo(f"{identity}/{identity}_{k}.png")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
                label_rows.append(
                    {
                        "image": f"{identity}/{identity}_{k}.png",
                        "identity": identity,
                        "race_name": race,
                    }
                )
            record = json.dumps({"identity": identity, "race_name": race}).encode("utf-8")
            info = tarfile.TarInfo(f"{identity}/{identity}_0.json")
            info.size = len(record)
            archive.addfile(info, io.BytesIO(record))
    if with_labels_jsonl:
        (root / "labels.jsonl").write_text(
            "\n".join(json.dumps(row) for row in label_rows) + "\n", encoding="utf-8"
        )


def test_synthfaces_asian_preset_builds_valid_manifest_and_extracts_images(tmp_path):
    raw = tmp_path / "raw"
    out = tmp_path / "out"
    _make_synthfaces(raw)

    result = import_dataset("synthfaces", raw, out, preset="synthfaces-asian-mini", seed=20261012)
    manifest = result.manifest
    assert manifest["dataset_id"] == "synthfaces-asian-mini-v1"
    assert manifest["source"]["key"] == "synthfaces"
    assert manifest["source"]["real_faces"] is False
    assert manifest["counts"] == {
        "identities_total": 12,
        "calib_identities": 6,
        "test_identities": 2,
        "unknown_identities": 4,
        "images_total": 120,
        "calib_images": 60,
        "test_images": 20,
        "unknown_images": 40,
    }
    assert {identity["ethnicity"] for identity in manifest["identities"]} == {"asian"}
    assert all(identity["label"].startswith("sf_") for identity in manifest["identities"])
    assert not set(manifest["split"]["calib"]) & set(manifest["split"]["test"])
    assert load_manifest(result.manifest_path) == manifest

    extracted = sorted((out / "images").rglob("*.png"))
    assert len(extracted) == 120
    assert result.data_root == out
    for identity in manifest["identities"]:
        assert len(identity["images"]) == 10
        for image in identity["images"]:
            assert (out / image["rel_path"]).is_file()
            assert len(image["sha256"]) == 64
            assert image["width"] == 16 and image["height"] == 16


def test_synthfaces_is_deterministic_and_falls_back_to_tar_json_labels(tmp_path):
    raw = tmp_path / "raw"
    _make_synthfaces(raw, with_labels_jsonl=False)
    first = import_dataset(
        "synthfaces", raw, tmp_path / "out-a", preset="synthfaces-asian-mini", seed=5
    )
    second = import_dataset(
        "synthfaces", raw, tmp_path / "out-b", preset="synthfaces-asian-mini", seed=5
    )
    assert first.manifest["manifest_sha256"] == second.manifest["manifest_sha256"]
    assert first.manifest["split"] == second.manifest["split"]
    assert {identity["ethnicity"] for identity in first.manifest["identities"]} == {"asian"}


def test_synthfaces_mixed_preset_keeps_both_ethnicity_slices(tmp_path):
    raw = tmp_path / "raw"
    _make_synthfaces(raw, n_asian=2, n_other=2, images_per_identity=5)
    result = import_dataset(
        "synthfaces",
        raw,
        tmp_path / "out",
        preset="synthfaces-mixed-1200",
        seed=3,
        overrides={"n_known": 4, "n_unknown": 0, "images_per_identity": 5, "races": None},
    )
    ethnicities = {identity["ethnicity"] for identity in result.manifest["identities"]}
    assert ethnicities == {"asian", "non_asian"}
    assert result.manifest["selection"]["races"] == "all"


def test_synthfaces_reports_missing_data_clearly(tmp_path):
    with pytest.raises(DatasetImportError, match="SynthFaces root does not exist"):
        import_dataset("synthfaces", tmp_path / "missing", tmp_path / "out")


# ---------------------------------------------------------------------------
# RFW fixture: test/data/<Group>/<identity>/<identity>_<k>.jpg
# ---------------------------------------------------------------------------


def _make_rfw(root: Path, *, n_asian: int = 44, n_other: int = 6) -> None:
    for group, count in (("Asian", n_asian), ("Caucasian", n_other)):
        for index in range(count):
            identity = f"{index:04d}"
            for k in range(2):
                _write(
                    root / "test" / "data" / group / identity / f"{identity}_{k}.jpg",
                    (index % 255, 40 + k * 30, 120),
                    "JPEG",
                )


def test_rfw_requires_explicit_real_face_opt_in(tmp_path):
    raw = tmp_path / "rfw"
    _make_rfw(raw)
    with pytest.raises(DatasetImportError, match="REAL faces"):
        import_dataset("rfw", raw, raw, preset="rfw-asian-mini")
    assert not (raw / "manifest.json").exists()


def test_rfw_asian_preset_maps_group_to_ethnicity(tmp_path):
    raw = tmp_path / "rfw"
    _make_rfw(raw)
    result = import_dataset(
        "rfw", raw, raw, preset="rfw-asian-mini", allow_real_faces=True, seed=20261012
    )
    manifest = result.manifest
    assert result.data_root == raw
    assert manifest["counts"]["identities_total"] == 40
    assert manifest["counts"]["calib_identities"] == 30
    assert manifest["counts"]["test_identities"] == 10
    assert manifest["counts"]["images_total"] == 80
    assert {identity["ethnicity"] for identity in manifest["identities"]} == {"asian"}
    assert all(identity["label"].startswith("rfw_Asian_") for identity in manifest["identities"])
    for identity in manifest["identities"]:
        for image in identity["images"]:
            assert image["rel_path"].startswith("test/data/Asian/")
            assert (raw / image["rel_path"]).is_file()
    assert "test-only benchmark" in manifest["selection"]["note"]


def test_rfw_four_groups_assigns_asian_and_non_asian(tmp_path):
    raw = tmp_path / "rfw"
    _make_rfw(raw, n_asian=2, n_other=2)
    result = import_dataset(
        "rfw",
        raw,
        raw,
        preset="rfw-four-groups",
        allow_real_faces=True,
        seed=1,
        overrides={"groups": ["Asian", "Caucasian"], "n_known": 4, "n_unknown": 0},
    )
    ethnicities = {identity["ethnicity"] for identity in result.manifest["identities"]}
    assert "asian" in ethnicities and "non_asian" in ethnicities


# ---------------------------------------------------------------------------
# CASIA-FaceV5 fixture: <root>/<000..499>/<id>_<k>.bmp
# ---------------------------------------------------------------------------


def _make_casia(root: Path, *, n_identities: int = 26) -> None:
    for index in range(n_identities):
        folder = f"{index:03d}"
        for k in range(5):
            _write(root / folder / f"{folder}_{k}.bmp", (index * 7 % 255, 90, 90 + k), "BMP")


def test_casia_facev5_preset_uses_root_relative_paths(tmp_path):
    raw = tmp_path / "casia"
    _make_casia(raw)
    result = import_dataset(
        "casia_facev5", raw, raw, preset="casia-v5-mini", allow_real_faces=True, seed=7
    )
    manifest = result.manifest
    assert set(manifest["counts"].values()) >= {24, 120}
    assert manifest["counts"]["identities_total"] == 24
    assert manifest["counts"]["calib_identities"] == 12
    assert manifest["counts"]["test_identities"] == 4
    assert manifest["counts"]["unknown_identities"] == 8
    assert {identity["ethnicity"] for identity in manifest["identities"]} == {"asian"}
    sample = manifest["identities"][0]["images"][0]
    assert sample["rel_path"].endswith(".bmp") and not Path(sample["rel_path"]).is_absolute()
    assert (raw / sample["rel_path"]).is_file()
    assert "cfv5_" in manifest["identities"][0]["label"]


def test_fairface_cannot_be_imported(tmp_path):
    with pytest.raises(DatasetImportError, match="no importer"):
        import_dataset("fairface", tmp_path, tmp_path)


def test_unknown_preset_is_rejected(tmp_path):
    with pytest.raises(DatasetImportError, match="unknown preset"):
        import_dataset("synthfaces", tmp_path, tmp_path, preset="does-not-exist")


# ---------------------------------------------------------------------------
# End-to-end: imported Asian manifest -> verification + slices + identification
# ---------------------------------------------------------------------------


class _MeanColorEmbedder:
    model_id = "test-mean-colour"
    dim = 3

    def meta(self):
        return {"model_id": self.model_id, "dim": self.dim, "note": "test fixture"}

    def embed_file(self, path):
        with Image.open(path) as image:
            rgb = image.convert("RGB").resize((4, 4))
            import numpy as np

        array = np.asarray(rgb, dtype=np.float64)
        means = [float(array[:, :, channel].mean()) for channel in range(3)]
        norm = sum(value * value for value in means) ** 0.5 or 1.0
        return tuple(value / norm for value in means)


def test_imported_asian_manifest_runs_slices_and_identification(tmp_path):
    raw = tmp_path / "raw"
    out = tmp_path / "out"
    _make_synthfaces(raw)
    result = import_dataset("synthfaces", raw, out, preset="synthfaces-asian-mini", seed=20261012)
    run_dir = tmp_path / "run"
    metrics = run_verification(
        result.manifest,
        result.data_root,
        run_dir,
        _MeanColorEmbedder(),
        target_far=0.05,
        n_boot=20,
        run_id="import-run",
        created_at="2026-12-23T00:00:00Z",
        manifest_path=str(result.manifest_path),
    )
    assert metrics["dataset"]["source"]["key"] == "synthfaces"
    slices = metrics["slices"]
    assert slices["asian"]["genuine"]["n_pairs"] == 90  # 2 test identities x C(10, 2)
    assert slices["asian"]["impostor"]["n_pairs"] == 100
    identification = metrics["identification"]
    assert identification["probes"] == {"known": 18, "unknown": 40}
    assert "closed_set_rank1" in identification["metrics"]
    for name in (
        "slices.json",
        "identification.json",
        "embeddings.npy",
        "embeddings_index.json",
    ):
        assert (run_dir / name).is_file(), name
    run_meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run_meta["data_root"] == str(out.resolve())
    assert run_meta["manifest_path"] == str(result.manifest_path.resolve())


# ---------------------------------------------------------------------------
# Cleaned_Augmented_CASIA_FaceV5 fixture: <000..>/<id>_<0..4>.jpg + augmented copies
# ---------------------------------------------------------------------------


def _make_casia_hf(root: Path, *, n_identities: int = 26, augmented_per_id: int = 2) -> None:
    for index in range(n_identities):
        folder = f"{index:03d}"
        directory = root / folder
        for k in range(5):
            _write(directory / f"{folder}_{k}.jpg", (index * 9 % 255, 100, 60 + k), "JPEG")
        for a in range(augmented_per_id):
            _write(directory / f"{folder}_{a}_blured.jpg", (index * 9 % 255, 120, 40), "JPEG")
            _write(directory / f"{folder}_{a}_flip.jpg", (index * 9 % 255, 80, 90), "JPEG")


def test_casia_hf_requires_real_face_opt_in(tmp_path):
    raw = tmp_path / "casia_hf"
    _make_casia_hf(raw)
    with pytest.raises(DatasetImportError, match="REAL faces"):
        import_dataset("casia_facev5_hf", raw, raw, preset="casia-hf-mini")
    assert not (raw / "manifest.json").exists()


def test_casia_hf_uses_only_base_images_not_augmented_copies(tmp_path):
    raw = tmp_path / "casia_hf"
    _make_casia_hf(raw)
    result = import_dataset(
        "casia_facev5_hf", raw, raw, preset="casia-hf-mini", allow_real_faces=True, seed=7
    )
    manifest = result.manifest
    assert manifest["counts"]["identities_total"] == 24
    assert manifest["counts"]["calib_identities"] == 12
    assert manifest["counts"]["test_identities"] == 4
    assert manifest["counts"]["unknown_identities"] == 8
    assert manifest["counts"]["images_total"] == 120
    assert manifest["selection"]["augmented_images_excluded"] == 26 * 4
    assert {identity["ethnicity"] for identity in manifest["identities"]} == {"asian"}
    assert all(identity["label"].startswith("cfvhf_") for identity in manifest["identities"])
    assert result.data_root == raw
    for identity in manifest["identities"]:
        assert len(identity["images"]) == 5
        names = [Path(image["rel_path"]).name for image in identity["images"]]
        assert all(re.match(r"^\d{3}_[0-4]\.jpg$", name) for name in names)
        assert not any("blured" in name or "flip" in name for name in names)
        for image in identity["images"]:
            assert (raw / image["rel_path"]).is_file()


def test_casia_hf_handles_nested_extracted_folder(tmp_path):
    root = tmp_path / "casia"
    _make_casia_hf(root / "Cleaned_CASIA_FaceV5")
    result = import_dataset(
        "casia_facev5_hf", root, root, preset="casia-hf-mini", allow_real_faces=True, seed=2
    )
    assert result.manifest["counts"]["identities_total"] == 24
    rel = result.manifest["identities"][0]["images"][0]["rel_path"]
    assert rel.startswith("Cleaned_CASIA_FaceV5/")
    assert (root / rel).is_file()


# ---------------------------------------------------------------------------
# LFW fixture: <Name>/<Name>_0001.jpg (identity_folder adapter)
# ---------------------------------------------------------------------------


def _make_lfw(root: Path, *, n_multi: int = 44, n_single: int = 3) -> None:
    for index in range(n_multi):
        name = f"Person_{index:03d}"
        for k in (1, 2):
            _write(root / name / f"{name}_{k:04d}.jpg", (index * 5 % 255, 130, 70), "JPEG")
    for index in range(n_single):
        name = f"Solo_{index:03d}"
        _write(root / name / f"{name}_0001.jpg", (10, 10 + index, 10), "JPEG")


def test_lfw_import_skips_single_image_identities_and_needs_opt_in(tmp_path):
    raw = tmp_path / "lfw"
    _make_lfw(raw)
    with pytest.raises(DatasetImportError, match="REAL faces"):
        import_dataset("lfw", raw, raw, preset="lfw-mini")
    result = import_dataset(
        "lfw",
        raw,
        raw,
        preset="lfw-verify-200",
        allow_real_faces=True,
        seed=5,
        overrides={"n_known": 40, "n_unknown": 0},
    )
    manifest = result.manifest
    assert manifest["counts"]["identities_total"] == 40
    assert manifest["counts"]["calib_identities"] == 28
    assert manifest["counts"]["test_identities"] == 12
    assert manifest["counts"]["images_total"] == 80
    assert {identity["ethnicity"] for identity in manifest["identities"]} == {"unspecified"}
    assert all(identity["label"].startswith("lfw_") for identity in manifest["identities"])
    assert all("Solo" not in identity["label"] for identity in manifest["identities"])
    sample = manifest["identities"][0]["images"][0]["rel_path"]
    assert sample.endswith("_0001.jpg") or sample.endswith("_0002.jpg")
    assert (raw / sample).is_file()


# ---------------------------------------------------------------------------
# ORL / AT&T fixture: <01..40>/<k>.pgm grayscale, 10 per identity
# ---------------------------------------------------------------------------


def _make_orl(root: Path, *, n_identities: int = 26) -> None:
    for index in range(n_identities):
        folder = f"{index + 1:02d}"
        for k in range(1, 11):
            path = root / folder / f"{k}.pgm"
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("L", (24, 24), (index * 9 + k * 3) % 256).save(path)


def test_orl_identity_folder_imports_pgm_grayscale(tmp_path):
    raw = tmp_path / "orl"
    _make_orl(raw)
    with pytest.raises(DatasetImportError, match="REAL faces"):
        import_dataset("att_orl", raw, raw, preset="orl-mini")
    result = import_dataset("att_orl", raw, raw, preset="orl-mini", allow_real_faces=True, seed=3)
    manifest = result.manifest
    assert manifest["counts"]["identities_total"] == 24
    assert manifest["counts"]["calib_identities"] == 12
    assert manifest["counts"]["test_identities"] == 4
    assert manifest["counts"]["unknown_identities"] == 8
    assert manifest["counts"]["images_total"] == 240
    assert {identity["ethnicity"] for identity in manifest["identities"]} == {"unspecified"}
    assert all(identity["label"].startswith("att_orl_") for identity in manifest["identities"])
    sample = manifest["identities"][0]["images"][0]
    assert sample["rel_path"].endswith(".pgm")
    assert (raw / sample["rel_path"]).is_file()
    assert sample["width"] == 24 and sample["height"] == 24
