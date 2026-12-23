"""FaceSynth FastAPI application: evaluation browsing, verification, review."""

from __future__ import annotations

import json
import mimetypes
import re
from pathlib import Path
from typing import Any

from .. import __version__
from ..config import artifacts_dir as default_artifacts_dir
from ..dataset.builders import describe_sources
from ..dataset.manifest import ManifestError, load_manifest
from ..domain.decision import decide_identify, decide_verify
from ..eval.artifacts import load_embeddings
from ..eval.runner import cosine_similarity
from ..store.reviews import VALID_DECISIONS, ReviewError, ReviewStore

try:  # FastAPI is optional at import time; annotate Request at module level for FastAPI
    from fastapi import Request as _RequestType
except ImportError:  # pragma: no cover - exercised only without the api extra
    _RequestType = Any  # type: ignore[assignment,misc]

try:  # FastAPI is optional at import time; annotate Request at module level for FastAPI
    from fastapi import Request as _RequestType
except ImportError:  # pragma: no cover - exercised only without the api extra
    _RequestType = Any  # type: ignore[assignment,misc]

_RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
_KINDS = {"FA": "false_accepts", "FR": "false_rejects", "REVIEW": "reviews"}


class RunNotFoundError(LookupError):
    pass


class RunDataError(RuntimeError):
    pass


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class RunStore:
    """Read-only view over ``artifacts/runs/<run_id>`` plus image resolution."""

    def __init__(self, runs_dir: Path) -> None:
        self.runs_dir = runs_dir
        self._embedding_cache: dict[str, tuple[float, dict[str, list[float]]]] = {}
        self._manifest_cache: dict[str, Any] = {}

    def run_ids(self) -> list[str]:
        if not self.runs_dir.is_dir():
            return []
        ids = [
            child.name
            for child in self.runs_dir.iterdir()
            if child.is_dir() and (child / "metrics.json").is_file()
        ]
        return sorted(ids)

    def run_dir(self, run_id: str) -> Path:
        if not _RUN_ID_RE.match(run_id):
            raise RunNotFoundError(f"invalid run_id: {run_id!r}")
        directory = self.runs_dir / run_id
        if not (directory / "metrics.json").is_file():
            raise RunNotFoundError(f"run not found: {run_id}")
        return directory

    def metrics(self, run_id: str) -> dict[str, Any]:
        return _read_json(self.run_dir(run_id) / "metrics.json")

    def run_meta(self, run_id: str) -> dict[str, Any]:
        path = self.run_dir(run_id) / "run.json"
        return _read_json(path) if path.is_file() else {}

    def manifest(self, run_id: str) -> dict[str, Any]:
        run_meta = self.run_meta(run_id)
        manifest_path = run_meta.get("manifest_path")
        if not manifest_path:
            raise RunDataError("run.json has no manifest_path; re-run evaluation with v0.2")
        key = f"{run_id}:{manifest_path}"
        if key not in self._manifest_cache:
            try:
                self._manifest_cache[key] = load_manifest(manifest_path)
            except ManifestError as exc:
                raise RunDataError(f"cannot load manifest for run {run_id}: {exc}") from exc
        return self._manifest_cache[key]

    def data_root(self, run_id: str) -> Path:
        root = self.run_meta(run_id).get("data_root")
        if not root:
            raise RunDataError("run.json has no data_root; re-run evaluation with v0.2")
        return Path(root)

    def image_index(self, run_id: str) -> dict[str, dict[str, Any]]:
        manifest = self.manifest(run_id)
        index: dict[str, dict[str, Any]] = {}
        for identity in manifest["identities"]:
            for image in identity["images"]:
                index[image["image_id"]] = {
                    "image_id": image["image_id"],
                    "identity": identity["label"],
                    "split": identity["split"],
                    "ethnicity": identity.get("ethnicity", "unspecified"),
                    "rel_path": image["rel_path"],
                    "width": image.get("width"),
                    "height": image.get("height"),
                }
        return index

    def image_path(self, run_id: str, image_id: str) -> Path:
        index = self.image_index(run_id)
        entry = index.get(image_id)
        if entry is None:
            raise KeyError(image_id)
        root = self.data_root(run_id).resolve()
        candidate = (root / entry["rel_path"]).resolve()
        if not candidate.is_relative_to(root):
            raise RunDataError("image path escapes the dataset root")
        if not candidate.is_file():
            raise RunDataError(f"image file missing on disk: {candidate}")
        return candidate

    def embeddings(self, run_id: str) -> dict[str, list[float]]:
        directory = self.run_dir(run_id)
        npy = directory / "embeddings.npy"
        marker = (
            npy.stat().st_mtime
            if npy.is_file()
            else (directory / "embeddings.json").stat().st_mtime
        )
        cached = self._embedding_cache.get(run_id)
        if cached and cached[0] == marker:
            return cached[1]
        embeddings = load_embeddings(directory)
        self._embedding_cache[run_id] = (marker, embeddings)
        return embeddings

    def errors(self, run_id: str) -> dict[str, list[dict[str, Any]]]:
        return _read_json(self.run_dir(run_id) / "errors.json")

    def identification(self, run_id: str) -> dict[str, Any] | None:
        path = self.run_dir(run_id) / "identification.json"
        return _read_json(path) if path.is_file() else None

    def summary(self, run_id: str) -> dict[str, Any]:
        metrics = self.metrics(run_id)
        test = metrics.get("test", {})
        return {
            "run_id": run_id,
            "created_at": metrics.get("created_at"),
            "protocol": metrics.get("protocol"),
            "dataset_id": metrics.get("dataset", {}).get("dataset_id"),
            "source_key": metrics.get("dataset", {}).get("source", {}).get("key"),
            "model_id": metrics.get("model", {}).get("model_id"),
            "stub": bool(metrics.get("stub")),
            "target_far": metrics.get("calibration", {}).get("target_far"),
            "tau": test.get("thresholds", {}).get("tau"),
            "far": test.get("threshold_metrics", {}).get("far"),
            "frr": test.get("threshold_metrics", {}).get("frr"),
            "auc": test.get("auc"),
            "eer": test.get("eer"),
            "review_rate": test.get("gray_zone", {}).get("review_rate"),
            "false_accepts": metrics.get("error_summary", {}).get("false_accepts"),
            "false_rejects": metrics.get("error_summary", {}).get("false_rejects"),
        }


def _quality(path: Path) -> dict[str, Any]:
    try:
        from ..ml.quality import assess_image

        return assess_image(path)
    except Exception as exc:  # noqa: BLE001 - quality flags must never break verification
        return {"quality_flags": [], "error": str(exc)}


def create_app(
    artifacts_dir: str | Path | None = None,
    db_path: str | Path | None = None,
) -> Any:
    try:
        from fastapi import FastAPI, HTTPException, Query
        from fastapi.responses import FileResponse, Response
        from fastapi.staticfiles import StaticFiles
    except ImportError as exc:  # pragma: no cover - exercised only without the api extra
        raise RuntimeError(
            "FastAPI is not installed; install the api extra: pip install -e '.[api]'"
        ) from exc

    artifacts_root = Path(artifacts_dir) if artifacts_dir else default_artifacts_dir()
    runs_dir = artifacts_root / "runs"
    store = RunStore(runs_dir)
    reviews = ReviewStore(db_path or (artifacts_root / "facesynth.sqlite"))

    app = FastAPI(
        title="FaceSynth API",
        version=__version__,
        description=(
            "Initial complete API: dataset catalogue, evaluation runs, misjudgment gallery, "
            "1:1 verification, 1:N identification and human review."
        ),
    )

    async def read_body(request: _RequestType) -> dict[str, Any]:
        try:
            payload = await request.json()
        except Exception as exc:  # noqa: BLE001 - malformed JSON is a client error
            raise HTTPException(status_code=422, detail="request body must be JSON") from exc
        if not isinstance(payload, dict):
            raise HTTPException(status_code=422, detail="request body must be a JSON object")
        return payload

    def require_str(payload: dict[str, Any], field: str) -> str:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise HTTPException(
                status_code=422, detail=f"field {field!r} must be a non-empty string"
            )
        return value

    def get_run(run_id: str) -> None:
        try:
            store.run_dir(run_id)
        except RunNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    def run_context(run_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        get_run(run_id)
        try:
            return store.metrics(run_id), store.run_meta(run_id)
        except (RunDataError, OSError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "version": __version__,
            "stage": "initial",
            "runs": len(store.run_ids()),
        }

    @app.get("/api/v1/meta")
    def meta() -> dict[str, object]:
        return {
            "version": __version__,
            "stage": "initial",
            "models": ["stub", "arcface_r50"],
            "kc1": ["identity_split", "far_threshold", "gray_zone", "cluster_bootstrap"],
            "datasets": [spec["key"] for spec in describe_sources()],
            "endpoints_implemented": [
                "/health",
                "/api/v1/meta",
                "/api/v1/datasets",
                "/api/v1/runs",
                "/api/v1/runs/{run_id}",
                "/api/v1/runs/{run_id}/images",
                "/api/v1/runs/{run_id}/images/{image_id}",
                "/api/v1/runs/{run_id}/errors",
                "/api/v1/runs/{run_id}/identification",
                "/api/v1/verify",
                "/api/v1/identify",
                "/api/v1/reviews",
            ],
            "review_decisions": list(VALID_DECISIONS),
        }

    @app.get("/api/v1/datasets")
    def datasets() -> dict[str, object]:
        return {"sources": describe_sources()}

    @app.get("/api/v1/runs")
    def list_runs() -> dict[str, object]:
        items = []
        for run_id in store.run_ids():
            try:
                items.append(store.summary(run_id))
            except (RunNotFoundError, OSError, ValueError):
                # skip folders that are not valid run ids or have broken metrics
                continue
        items.sort(key=lambda item: (item.get("created_at") or "", item["run_id"]), reverse=True)
        return {"runs": items}

    @app.get("/api/v1/runs/{run_id}")
    def get_run_detail(run_id: str) -> dict[str, object]:
        metrics, run_meta = run_context(run_id)
        return {
            "run_id": run_id,
            "run": run_meta,
            "metrics": metrics,
            "reviews": reviews.summary(run_id),
            "has_identification": (store.run_dir(run_id) / "identification.json").is_file(),
            "has_manifest": bool(run_meta.get("manifest_path")),
        }

    @app.get("/api/v1/runs/{run_id}/images")
    def list_images(run_id: str) -> dict[str, object]:
        get_run(run_id)
        try:
            index = store.image_index(run_id)
        except (RunDataError, ManifestError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        images = [
            {**entry, "url": f"/api/v1/runs/{run_id}/images/{entry['image_id']}"}
            for entry in index.values()
        ]
        return {"run_id": run_id, "images": images}

    @app.get("/api/v1/runs/{run_id}/images/{image_id}")
    def get_image(run_id: str, image_id: str) -> Any:
        get_run(run_id)
        try:
            path = store.image_path(run_id, image_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"unknown image_id: {image_id}") from exc
        except (RunDataError, ManifestError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if path.suffix.lower() in {".ppm", ".pgm"}:
            # PPM (stub) and PGM (ORL/AT&T) are not browser-renderable; transcode to PNG for the UI.
            import io

            from PIL import Image

            with Image.open(path) as image:
                buffer = io.BytesIO()
                image.convert("RGB").resize((192, 192), Image.Resampling.NEAREST).save(
                    buffer, format="PNG"
                )
            return Response(content=buffer.getvalue(), media_type="image/png")
        media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        return FileResponse(path, media_type=media_type)

    @app.get("/api/v1/runs/{run_id}/errors")
    def list_errors(
        run_id: str,
        kind: str = Query(default="FA"),
        limit: int = Query(default=60, ge=1, le=500),
    ) -> dict[str, object]:
        get_run(run_id)
        if kind not in _KINDS:
            raise HTTPException(status_code=400, detail=f"kind must be one of {sorted(_KINDS)}")
        try:
            errors = store.errors(run_id)
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        rows = list(errors.get(_KINDS[kind], []))
        reviewed = {item["pair_id"]: item for item in reviews.list(run_id)}
        items = []
        for row in rows[:limit]:
            items.append(
                {
                    **row,
                    "kind": kind,
                    "image_a_url": f"/api/v1/runs/{run_id}/images/{row['image_a']}",
                    "image_b_url": f"/api/v1/runs/{run_id}/images/{row['image_b']}",
                    "review": reviewed.get(row["pair_id"]),
                }
            )
        return {
            "run_id": run_id,
            "kind": kind,
            "total": len(rows),
            "returned": len(items),
            "items": items,
        }

    @app.get("/api/v1/runs/{run_id}/identification")
    def identification_detail(run_id: str) -> dict[str, object]:
        get_run(run_id)
        payload = store.identification(run_id)
        if payload is None:
            raise HTTPException(status_code=404, detail="this run has no identification results")
        return payload

    @app.post("/api/v1/verify")
    async def verify(request: _RequestType) -> dict[str, object]:
        body = await read_body(request)
        run_id = require_str(body, "run_id")
        image_id_a = require_str(body, "image_id_a")
        image_id_b = require_str(body, "image_id_b")
        use_quality = bool(body.get("use_quality", True))
        metrics, run_meta = run_context(run_id)
        thresholds = metrics.get("test", {}).get("thresholds", {})
        try:
            tau = float(thresholds["tau"])
            delta = float(thresholds["delta"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=409, detail="run has no frozen thresholds") from exc
        try:
            embeddings = store.embeddings(run_id)
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if image_id_a not in embeddings or image_id_b not in embeddings:
            raise HTTPException(status_code=404, detail="embedding not found for one of the images")
        score = cosine_similarity(embeddings[image_id_a], embeddings[image_id_b])
        try:
            index = store.image_index(run_id)
        except (RunDataError, ManifestError, OSError):
            index = {}
        info_a = index.get(image_id_a, {})
        info_b = index.get(image_id_b, {})
        quality_a: dict[str, Any] = {"quality_flags": []}
        quality_b: dict[str, Any] = {"quality_flags": []}
        if use_quality:
            try:
                quality_a = _quality(store.image_path(run_id, image_id_a))
                quality_b = _quality(store.image_path(run_id, image_id_b))
            except (RunDataError, KeyError, OSError):
                pass
        flags = [*quality_a.get("quality_flags", []), *quality_b.get("quality_flags", [])]
        decision = decide_verify(score, tau, delta, quality_flags=flags)
        return {
            "run_id": run_id,
            "image_a": image_id_a,
            "image_b": image_id_b,
            "identity_a": info_a.get("identity"),
            "identity_b": info_b.get("identity"),
            "ethnicity_a": info_a.get("ethnicity"),
            "ethnicity_b": info_b.get("ethnicity"),
            "same_identity": info_a.get("identity") == info_b.get("identity"),
            "score": score,
            "tau": tau,
            "tau_lo": tau - delta,
            "delta": delta,
            "decision": decision.decision.value,
            "reason_codes": list(decision.reason_codes),
            "quality_a": quality_a,
            "quality_b": quality_b,
            "quality_flags": flags,
            "stub": bool(metrics.get("stub")),
            "model_id": metrics.get("model", {}).get("model_id"),
            "margin": run_meta.get("config", {}).get("margin", 0.05),
        }

    @app.post("/api/v1/identify")
    async def identify(request: _RequestType) -> dict[str, object]:
        body = await read_body(request)
        run_id = require_str(body, "run_id")
        image_id = require_str(body, "image_id")
        raw_top_k = body.get("top_k", 5)
        if (
            isinstance(raw_top_k, bool)
            or not isinstance(raw_top_k, int)
            or not 1 <= raw_top_k <= 20
        ):
            raise HTTPException(status_code=422, detail="top_k must be an integer in [1, 20]")
        top_k = raw_top_k
        use_quality = bool(body.get("use_quality", True))
        metrics, run_meta = run_context(run_id)
        thresholds = metrics.get("test", {}).get("thresholds", {})
        try:
            tau = float(thresholds["tau"])
            delta = float(thresholds["delta"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=409, detail="run has no frozen thresholds") from exc
        margin = float(run_meta.get("config", {}).get("margin", 0.05))
        try:
            embeddings = store.embeddings(run_id)
            index = store.image_index(run_id)
            manifest = store.manifest(run_id)
        except (OSError, ValueError, RunDataError, ManifestError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if image_id not in embeddings:
            raise HTTPException(status_code=404, detail=f"unknown image_id: {image_id}")
        gallery: list[tuple[str, str]] = []
        for identity in sorted(manifest["identities"], key=lambda item: item["label"]):
            if identity["split"] not in ("calib", "test"):
                continue
            images = sorted(
                identity["images"], key=lambda image: (image.get("index", 0), image["image_id"])
            )
            gallery.append((identity["label"], images[0]["image_id"]))
        probe = embeddings[image_id]
        scores = [
            (label, cosine_similarity(probe, embeddings[gallery_image]))
            for label, gallery_image in gallery
            if gallery_image in embeddings
        ]
        decision = decide_identify(scores, tau, delta, margin, top_k=top_k)
        quality: dict[str, Any] = {"quality_flags": []}
        if use_quality:
            try:
                quality = _quality(store.image_path(run_id, image_id))
            except (RunDataError, KeyError, OSError):
                pass
        true_identity = index.get(image_id, {}).get("identity")
        payload = decision.to_dict()
        return {
            "run_id": run_id,
            "image_id": image_id,
            "true_identity": true_identity,
            "top1_is_true": decision.label == true_identity if decision.label else None,
            "tau": tau,
            "tau_lo": tau - delta,
            "delta": delta,
            "margin": margin,
            "gallery_size": len(gallery),
            "quality": quality,
            "stub": bool(metrics.get("stub")),
            **payload,
        }

    @app.post("/api/v1/reviews")
    async def submit_review(request: _RequestType) -> dict[str, object]:
        body = await read_body(request)
        run_id = require_str(body, "run_id")
        pair_id = require_str(body, "pair_id")
        decision = require_str(body, "decision")
        note = body.get("note", "")
        error_type = body.get("error_type", "")
        if not isinstance(note, str) or not isinstance(error_type, str):
            raise HTTPException(status_code=422, detail="note and error_type must be strings")
        get_run(run_id)
        try:
            record = reviews.upsert(
                run_id=run_id,
                pair_id=pair_id,
                decision=decision,
                note=note,
                error_type=error_type,
            )
        except ReviewError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"review": record, "summary": reviews.summary(run_id)}

    @app.get("/api/v1/reviews")
    def list_reviews(run_id: str | None = None) -> dict[str, object]:
        if run_id:
            get_run(run_id)
        items = reviews.list(run_id)
        return {"reviews": items, "summary": reviews.summary(run_id)}

    dist_dir = Path(__file__).resolve().parents[4] / "apps" / "web" / "dist"
    if dist_dir.is_dir():
        app.mount("/app", StaticFiles(directory=str(dist_dir), html=True), name="web")

    return app


app = create_app()
