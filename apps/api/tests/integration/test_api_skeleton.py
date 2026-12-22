import pytest

fastapi = pytest.importorskip("fastapi")
from facesynth import __version__  # noqa: E402
from facesynth.api.app import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


def test_health_and_meta_skeleton():
    client = TestClient(create_app())
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == __version__

    meta = client.get("/api/v1/meta")
    assert meta.status_code == 200
    payload = meta.json()
    assert payload["stage"] == "skeleton"
    assert set(payload["kc1"]) == {
        "identity_split",
        "far_threshold",
        "gray_zone",
        "cluster_bootstrap",
    }
