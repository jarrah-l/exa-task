"""A small persistent key -> bytes cache (SQLite), for results of paid, deterministic API calls.

Query embeddings and LLM query plans go through it, so a restarted server or a rerun eval never asks
the API for the same thing twice. Keys are hashes of everything the result depends on (model,
prompt, input), so a change to any of them is simply a cache miss. Point lookups take well under a
millisecond, and nothing is loaded into memory up front.
"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
from pathlib import Path


def cache_key(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


class DiskCache:
    def __init__(self, path: Path, table: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.table = table
        self._lock = threading.Lock()  # one connection shared by the request threads
        self._db = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute(f"CREATE TABLE IF NOT EXISTS {table} (key TEXT PRIMARY KEY, value BLOB NOT NULL)")

    def get(self, key: str) -> bytes | None:
        with self._lock:
            row = self._db.execute(f"SELECT value FROM {self.table} WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def put(self, key: str, value: bytes) -> None:
        with self._lock:
            self._db.execute(f"INSERT OR REPLACE INTO {self.table} (key, value) VALUES (?, ?)", (key, value))

    def recent_values(self, limit: int) -> list[bytes]:
        """The most recently written values, newest first."""
        with self._lock:
            rows = self._db.execute(f"SELECT value FROM {self.table} ORDER BY rowid DESC LIMIT ?", (limit,)).fetchall()
        return [r[0] for r in rows]
