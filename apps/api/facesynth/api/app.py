"""FastAPI shell (skeleton stage). Business endpoints arrive in M3."""

from __future__ import annotations

from typing import Any

from .. import __version__


def create_app() -> Any:
    try:
        from fastapi import FastAPI
    except ImportError as exc:  # pragma: no cover - exercised only without the api extra
        raise RuntimeError(
            "FastAPI is not installed; install the api extra: pip install -e '.[api]'"
        ) from exc

    app = FastAPI(
        title="FaceSynth API",
        version=__version__,
        description=(
            "Skeleton API. Full verify / identify / evaluation / review endpoints arrive in M3."
        ),
    )

    @app.get("/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "version": __version__, "stage": "skeleton"}

    @app.get("/api/v1/meta")
    def meta() -> dict[str, object]:
        return {
            "version": __version__,
            "stage": "skeleton",
            "models": ["stub"],
            "kc1": ["identity_split", "far_threshold", "gray_zone", "cluster_bootstrap"],
            "endpoints_implemented": ["/health", "/api/v1/meta"],
        }

    return app


app = create_app()
