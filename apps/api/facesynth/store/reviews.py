"""SQLite-backed storage for human review decisions."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

VALID_DECISIONS = ("confirmed_error", "false_alarm", "inconclusive")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    run_id TEXT NOT NULL,
    pair_id TEXT NOT NULL,
    error_type TEXT NOT NULL DEFAULT '',
    decision TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    reviewer TEXT NOT NULL DEFAULT 'local',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (run_id, pair_id)
)
"""


class ReviewError(ValueError):
    """Raised when a review payload is invalid."""


class ReviewStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def upsert(
        self,
        *,
        run_id: str,
        pair_id: str,
        decision: str,
        note: str = "",
        error_type: str = "",
        reviewer: str = "local",
    ) -> dict[str, Any]:
        if not run_id.strip() or not pair_id.strip():
            raise ReviewError("run_id and pair_id must be non-empty")
        if decision not in VALID_DECISIONS:
            raise ReviewError(f"decision must be one of {VALID_DECISIONS}, got {decision!r}")
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO reviews (run_id, pair_id, error_type, decision, note, reviewer,
                                     created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id, pair_id) DO UPDATE SET
                    error_type = excluded.error_type,
                    decision = excluded.decision,
                    note = excluded.note,
                    reviewer = excluded.reviewer,
                    updated_at = excluded.updated_at
                """,
                (run_id, pair_id, error_type, decision, note[:2000], reviewer[:100], now, now),
            )
            row = conn.execute(
                "SELECT * FROM reviews WHERE run_id = ? AND pair_id = ?", (run_id, pair_id)
            ).fetchone()
        return dict(row)

    def get(self, run_id: str, pair_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM reviews WHERE run_id = ? AND pair_id = ?", (run_id, pair_id)
            ).fetchone()
        return dict(row) if row else None

    def list(self, run_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM reviews WHERE run_id = ? ORDER BY updated_at DESC, pair_id",
                    (run_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM reviews ORDER BY updated_at DESC, pair_id"
                ).fetchall()
        return [dict(row) for row in rows]

    def summary(self, run_id: str | None = None) -> dict[str, Any]:
        with self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT decision, COUNT(*) AS n FROM reviews WHERE run_id = ? GROUP BY decision",
                    (run_id,),
                ).fetchall()
                total = conn.execute(
                    "SELECT COUNT(*) FROM reviews WHERE run_id = ?", (run_id,)
                ).fetchone()[0]
            else:
                rows = conn.execute(
                    "SELECT decision, COUNT(*) AS n FROM reviews GROUP BY decision"
                ).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        counts = {decision: 0 for decision in VALID_DECISIONS}
        for row in rows:
            counts[row["decision"]] = int(row["n"])
        return {"total": int(total), **counts}
