import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from facesynth import __version__  # noqa: E402
from facesynth.api.app import create_app  # noqa: E402
from facesynth.dataset.stub import make_stub_dataset  # noqa: E402
from facesynth.eval.runner import run_verification  # noqa: E402
from facesynth.ml.stub_backend import StubEmbedder  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def demo(tmp_path):
    artifacts = tmp_path / "artifacts"
    data_root = tmp_path / "stub"
    manifest = make_stub_dataset(data_root, seed=7)
    run_verification(
        manifest,
        data_root,
        artifacts / "runs" / "demo",
        StubEmbedder(),
        target_far=0.2,
        seed=123,
        n_boot=20,
        run_id="demo",
        created_at="2026-12-23T00:00:00Z",
        manifest_path=str(data_root / "manifest.json"),
    )
    client = TestClient(create_app(artifacts_dir=artifacts, db_path=artifacts / "reviews.sqlite"))
    return client, manifest, artifacts


def test_health_meta_and_datasets(demo):
    client, _manifest, _artifacts = demo
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == __version__
    assert health.json()["runs"] == 1

    meta = client.get("/api/v1/meta").json()
    assert meta["stage"] == "initial"
    assert set(meta["kc1"]) == {
        "identity_split",
        "far_threshold",
        "gray_zone",
        "cluster_bootstrap",
    }
    assert "synthfaces" in meta["datasets"] and "rfw" in meta["datasets"]
    assert "/api/v1/verify" in meta["endpoints_implemented"]

    sources = {item["key"]: item for item in client.get("/api/v1/datasets").json()["sources"]}
    assert sources["synthfaces"]["real_faces"] is False
    assert sources["synthfaces"]["supported"] is True
    assert sources["rfw"]["real_faces"] is True
    assert sources["fairface"]["supported"] is False


def test_runs_and_detail(demo):
    client, _manifest, _artifacts = demo
    runs = client.get("/api/v1/runs").json()["runs"]
    assert [run["run_id"] for run in runs] == ["demo"]
    assert runs[0]["stub"] is True
    assert runs[0]["model_id"] == "stub"

    detail = client.get("/api/v1/runs/demo").json()
    assert detail["metrics"]["run_id"] == "demo"
    assert detail["metrics"]["test"]["pairs"] == {"genuine": 6, "impostor": 9}
    assert detail["has_manifest"] is True
    assert detail["reviews"]["total"] == 0
    assert client.get("/api/v1/runs/missing").status_code == 404
    assert client.get("/api/v1/runs/not..valid").status_code == 404


def test_images_are_listed_and_served(demo):
    client, manifest, _artifacts = demo
    payload = client.get("/api/v1/runs/demo/images").json()
    assert len(payload["images"]) == manifest["counts"]["images_total"] == 18
    first = payload["images"][0]
    assert first["split"] in {"calib", "test", "unknown"}
    assert first["ethnicity"] == "unspecified"
    response = client.get(first["url"])
    assert response.status_code == 200
    # stub images are PPM; the API transcodes them to PNG so browsers can display them
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")
    assert client.get("/api/v1/runs/demo/images/no-such-image").status_code == 404


def test_error_gallery_and_review_flow(demo):
    client, manifest, _artifacts = demo
    summary = client.get("/api/v1/runs/demo").json()["metrics"]["error_summary"]

    for kind, key in (("FA", "false_accepts"), ("FR", "false_rejects"), ("REVIEW", "review_pairs")):
        payload = client.get(f"/api/v1/runs/demo/errors?kind={kind}").json()
        assert payload["kind"] == kind
        assert payload["total"] == summary[key]
        assert payload["returned"] == len(payload["items"])
    assert client.get("/api/v1/runs/demo/errors?kind=NOPE").status_code == 400

    # pick the first pair from errors.json (any kind) and review it
    errors = __import__("json").loads(
        (_artifacts / "runs" / "demo" / "errors.json").read_text(encoding="utf-8")
    )
    candidate = (errors["false_accepts"] or errors["false_rejects"] or errors["reviews"] or [None])[
        0
    ]
    pair_id = candidate["pair_id"] if candidate else "stub_id_00_0:stub_id_01_0"
    error_type = candidate["error_type"] if candidate else "FA"

    posted = client.post(
        "/api/v1/reviews",
        json={
            "run_id": "demo",
            "pair_id": pair_id,
            "decision": "confirmed_error",
            "note": "side-lit blurry pair",
            "error_type": error_type,
        },
    )
    assert posted.status_code == 200
    assert posted.json()["review"]["decision"] == "confirmed_error"
    assert posted.json()["summary"]["confirmed_error"] == 1

    listing = client.get("/api/v1/reviews?run_id=demo").json()
    assert listing["summary"]["total"] == 1
    assert listing["reviews"][0]["pair_id"] == pair_id
    assert listing["reviews"][0]["note"] == "side-lit blurry pair"

    # updating the same pair overwrites rather than duplicates
    updated = client.post(
        "/api/v1/reviews",
        json={"run_id": "demo", "pair_id": pair_id, "decision": "inconclusive", "note": "recheck"},
    ).json()
    assert updated["summary"]["total"] == 1
    assert updated["summary"]["inconclusive"] == 1
    assert updated["summary"]["confirmed_error"] == 0

    bad = client.post(
        "/api/v1/reviews",
        json={"run_id": "demo", "pair_id": pair_id, "decision": "maybe"},
    )
    assert bad.status_code == 400
    missing = client.post(
        "/api/v1/reviews",
        json={"run_id": "nope", "pair_id": pair_id, "decision": "confirmed_error"},
    )
    assert missing.status_code == 404


def test_verify_endpoint_matches_frozen_thresholds(demo):
    client, manifest, _artifacts = demo
    identity = manifest["identities"][0]
    image_a = identity["images"][0]["image_id"]
    image_b = identity["images"][1]["image_id"]
    other = manifest["identities"][1]["images"][0]["image_id"]
    metrics = client.get("/api/v1/runs/demo").json()["metrics"]
    tau = metrics["test"]["thresholds"]["tau"]

    same = client.post(
        "/api/v1/verify", json={"run_id": "demo", "image_id_a": image_a, "image_id_b": image_b}
    )
    assert same.status_code == 200
    body = same.json()
    assert body["same_identity"] is True
    assert body["tau"] == pytest.approx(tau)
    assert body["score"] >= tau
    # 24x24 stub images are flagged LOW_RESOLUTION, which blocks auto-accept and routes to REVIEW
    assert body["decision"] == "REVIEW"
    assert "QUALITY_BLOCKED_AUTO_ACCEPT" in body["reason_codes"]
    assert "LOW_RESOLUTION" in body["quality_flags"]

    # disabling quality gating demonstrates the pure score decision (ACCEPT at score >= tau)
    unguarded = client.post(
        "/api/v1/verify",
        json={
            "run_id": "demo",
            "image_id_a": image_a,
            "image_id_b": image_b,
            "use_quality": False,
        },
    ).json()
    assert unguarded["decision"] == "ACCEPT"
    assert unguarded["quality_flags"] == []

    different = client.post(
        "/api/v1/verify", json={"run_id": "demo", "image_id_a": image_a, "image_id_b": other}
    ).json()
    assert different["same_identity"] is False
    assert different["score"] < tau

    missing = client.post(
        "/api/v1/verify", json={"run_id": "demo", "image_id_a": image_a, "image_id_b": "nope"}
    )
    assert missing.status_code == 404


def test_identify_endpoint_returns_ranked_candidates(demo):
    client, manifest, _artifacts = demo
    probe = manifest["identities"][0]["images"][0]["image_id"]
    response = client.post(
        "/api/v1/identify", json={"run_id": "demo", "image_id": probe, "top_k": 3}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["gallery_size"] == 6
    assert len(body["candidates"]) == 3
    assert body["decision"] in {"IDENTIFIED", "REVIEW", "UNKNOWN"}
    assert body["true_identity"] == manifest["identities"][0]["label"]
    assert body["top1_is_true"] in {True, False, None}
    assert (
        client.post("/api/v1/identify", json={"run_id": "demo", "image_id": "nope"}).status_code
        == 404
    )
