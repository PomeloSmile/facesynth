"""Tests for the OpenXLab-backed DigiFace-1M fetcher script (no network)."""

from __future__ import annotations

import hashlib
import importlib.util
import zipfile
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[4] / "scripts" / "fetch_digiface_openxlab.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("fetch_digiface_openxlab", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _make_zip(path: Path, ids: range, per_id: int) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as zf:
        for sid in ids:
            for k in range(per_id):
                payload = hashlib.sha256(f"{sid}:{k}".encode()).digest() * 8
                zf.writestr(f"{sid}/{k}.png", payload)


def test_identity_map_groups_by_parent_folder(tmp_path):
    module = _load_module()
    zip_path = tmp_path / "subjects.zip"
    _make_zip(zip_path, range(3), 2)
    with zipfile.ZipFile(zip_path) as zf:
        groups = module._zip_identity_map(zf)
    assert sorted(groups) == ["0", "1", "2"]
    assert groups["1"] == ["1/0.png", "1/1.png"]


def test_extract_subset_picks_evenly_spaced_images_and_ids(tmp_path):
    module = _load_module()
    zip_path = tmp_path / "subjects.zip"
    _make_zip(zip_path, range(5), 6)
    out = tmp_path / "out"
    result = module.extract_subset(
        zip_path, out_dir=out, identities=3, images_per_id=3, verify=True, log=lambda *a, **k: None
    )
    assert result["identities"] == 3 and result["images"] == 9
    dirs = sorted(p.name for p in out.iterdir() if p.is_dir())
    assert dirs == ["0", "1", "2"]
    names = sorted(p.name for p in (out / "0").iterdir())
    assert names == ["00.png", "01.png", "02.png"]
    # 6 images -> 3 evenly spaced picks: indices 0, 2, 4
    expected = hashlib.sha256(b"0:0").digest() * 8
    assert (out / "0" / "00.png").read_bytes() == expected


def test_extract_subset_rejects_when_archive_has_too_few_identities(tmp_path):
    module = _load_module()
    zip_path = tmp_path / "subjects.zip"
    _make_zip(zip_path, range(2), 2)
    try:
        module.extract_subset(
            zip_path,
            out_dir=tmp_path / "out",
            identities=5,
            images_per_id=2,
            log=lambda *a, **k: None,
        )
    except RuntimeError as exc:
        assert "only 2 identities" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected RuntimeError for too few identities")
