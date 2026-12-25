"""The database: the main record of every call. Excel is only a copy of it."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

MAX_ATTEMPTS = 3

_SCHEMA = """
CREATE TABLE IF NOT EXISTS calls (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    call_id     TEXT UNIQUE,
    sha256      TEXT UNIQUE NOT NULL,
    source_path TEXT NOT NULL,
    file_name   TEXT NOT NULL,
    employee    TEXT,
    status      TEXT NOT NULL DEFAULT 'waiting',   -- waiting, processing, done, failed
    attempts    INTEGER NOT NULL DEFAULT 0,
    error       TEXT,
    result_json TEXT,
    excel_done  INTEGER NOT NULL DEFAULT 0,
    added_at    TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), isolation_level=None)  # autocommit
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(_SCHEMA)
        # a call that was being processed when the program stopped starts again
        self.db.execute("UPDATE calls SET status='waiting', updated_at=? WHERE status='processing'",
                        (_now(),))

    def add_file(self, path: Path, sha256: str, employee: str | None) -> str:
        row = self.db.execute("SELECT call_id FROM calls WHERE sha256=?", (sha256,)).fetchone()
        if row:
            return row["call_id"]
        cur = self.db.execute(
            "INSERT INTO calls (sha256, source_path, file_name, employee, added_at, updated_at) "
            "VALUES (?,?,?,?,?,?)",
            (sha256, str(path), Path(path).name, employee, _now(), _now()))
        call_id = f"CALL-{cur.lastrowid:04d}"
        self.db.execute("UPDATE calls SET call_id=? WHERE id=?", (call_id, cur.lastrowid))
        return call_id

    def known_hash(self, sha256: str) -> str | None:
        row = self.db.execute("SELECT call_id FROM calls WHERE sha256=?", (sha256,)).fetchone()
        return row["call_id"] if row else None

    def next_waiting(self) -> dict | None:
        row = self.db.execute("SELECT * FROM calls WHERE status='waiting' ORDER BY id LIMIT 1").fetchone()
        return dict(row) if row else None

    def start(self, call_id: str) -> None:
        self.db.execute("UPDATE calls SET status='processing', attempts=attempts+1, updated_at=? "
                        "WHERE call_id=?", (_now(), call_id))

    def finish(self, call_id: str, result: dict) -> None:
        self.db.execute("UPDATE calls SET status='done', error=NULL, result_json=?, excel_done=0, "
                        "updated_at=? WHERE call_id=?",
                        (json.dumps(result, ensure_ascii=False, default=str), _now(), call_id))

    def fail(self, call_id: str, error: str) -> None:
        row = self.get(call_id)
        final = row["attempts"] >= MAX_ATTEMPTS
        self.db.execute("UPDATE calls SET status=?, error=?, excel_done=0, updated_at=? WHERE call_id=?",
                        ("failed" if final else "waiting", error, _now(), call_id))

    def redo(self, call_id: str) -> None:
        """Process a call again (its Excel row is updated, not duplicated)."""
        self.db.execute("UPDATE calls SET status='waiting', attempts=0, error=NULL, updated_at=? "
                        "WHERE call_id=?", (_now(), call_id))

    def get(self, call_id: str) -> dict:
        return dict(self.db.execute("SELECT * FROM calls WHERE call_id=?", (call_id,)).fetchone())

    def all_calls(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM calls ORDER BY id")]

    def pending_excel(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM calls WHERE excel_done=0 AND status IN ('done','failed') ORDER BY id")]

    def mark_excel_done(self, call_ids: list[str]) -> None:
        self.db.executemany("UPDATE calls SET excel_done=1 WHERE call_id=?", [(c,) for c in call_ids])
