"""Tests for scripts/fetch_synthfaces.py (no network access)."""

from __future__ import annotations

import importlib.util
import ssl
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[4] / "scripts" / "fetch_synthfaces.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("fetch_synthfaces", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_build_file_url_shapes_dataset_resolve_url():
    module = _load_module()
    url = module.build_file_url(
        "https://hf-mirror.com/",
        "shredder67/synthfaces-faces-balanced",
        "data/train-00000-of-00061.tar",
    )
    assert url == (
        "https://hf-mirror.com/datasets/shredder67/synthfaces-faces-balanced"
        "/resolve/main/data/train-00000-of-00061.tar"
    )


def test_fetch_falls_back_to_next_endpoint_after_ssl_error(tmp_path, monkeypatch):
    module = _load_module()
    calls: list[str] = []

    def fake_download(url, dest, *, context=None, progress=True):
        calls.append(url)
        if "huggingface.co" in url:
            raise ssl.SSLError("certificate verify failed")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b'{"identity":"id1","race":"East Asian"}\n')
        return {
            "path": str(dest),
            "size": dest.stat().st_size,
            "sha256": "ab" * 32,
            "resumed_from": 0,
        }

    monkeypatch.setattr(module, "download_file", fake_download)
    monkeypatch.setattr(module, "_explain_ssl_error", lambda url, err: None)

    results = module.fetch(
        repo_id="shredder67/synthfaces-faces-balanced",
        files=("labels.jsonl",),
        local_dir=tmp_path,
        endpoints=("https://huggingface.co", "https://hf-mirror.com"),
        progress=False,
    )
    assert len(results) == 1
    assert calls == [
        module.build_file_url(
            "https://huggingface.co", "shredder67/synthfaces-faces-balanced", "labels.jsonl"
        ),
        module.build_file_url(
            "https://hf-mirror.com", "shredder67/synthfaces-faces-balanced", "labels.jsonl"
        ),
    ]
    assert (tmp_path / "labels.jsonl").is_file()


def test_build_ssl_context_insecure_disables_verification():
    module = _load_module()
    context = module._build_ssl_context(None, insecure=True)
    assert context.verify_mode == ssl.CERT_NONE
    assert context.check_hostname is False

    verified = module._build_ssl_context(None, insecure=False)
    assert verified.verify_mode == ssl.CERT_REQUIRED


def test_fetch_reports_failure_when_no_endpoint_works(tmp_path, monkeypatch):
    module = _load_module()

    def boom(url, dest, *, context=None, progress=True):
        raise ssl.SSLError("certificate verify failed")

    monkeypatch.setattr(module, "download_file", boom)
    monkeypatch.setattr(module, "_explain_ssl_error", lambda url, err: None)
    with pytest.raises(SystemExit, match="could not download labels.jsonl"):
        module.fetch(
            repo_id="shredder67/synthfaces-faces-balanced",
            files=("labels.jsonl",),
            local_dir=tmp_path,
            endpoints=("https://huggingface.co", "https://hf-mirror.com"),
            progress=False,
        )
