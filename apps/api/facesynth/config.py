"""Runtime paths and small repository helpers."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TARGET_FAR = 0.01
DEFAULT_MAX_REVIEW_RATE = 0.10


def data_dir() -> Path:
    return Path(os.environ.get("FACESYNTH_DATA_DIR", REPO_ROOT / "data"))


def artifacts_dir() -> Path:
    return Path(os.environ.get("FACESYNTH_ARTIFACTS_DIR", REPO_ROOT / "artifacts"))


def current_git_commit(cwd: Path | None = None) -> str | None:
    """Return the short HEAD commit if git is available, otherwise ``None``."""

    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(cwd or REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    commit = completed.stdout.strip()
    return commit or None
