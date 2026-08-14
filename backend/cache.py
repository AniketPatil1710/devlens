"""SQLite cache for raw GitHub pulls — skip re-fetching within the freshness window (Rules.md §5)."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

_SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_pulls (
    username TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);
"""


class RawPullCache:
    def __init__(self, db_path: str, freshness_hours: float):
        self._db_path = db_path
        self._freshness = timedelta(hours=freshness_hours)
        parent = Path(db_path).parent
        if str(parent) not in ("", "."):
            parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self._db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def get(self, username: str) -> dict[str, Any] | None:
        key = username.lower()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data, fetched_at FROM raw_pulls WHERE username = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        data, fetched_at = row
        fetched_dt = datetime.fromisoformat(fetched_at)
        if datetime.now(timezone.utc) - fetched_dt > self._freshness:
            return None
        return json.loads(data)

    def set(self, username: str, data: dict[str, Any]) -> None:
        key = username.lower()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO raw_pulls (username, data, fetched_at)
                VALUES (?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    data = excluded.data,
                    fetched_at = excluded.fetched_at
                """,
                (key, json.dumps(data), datetime.now(timezone.utc).isoformat()),
            )
