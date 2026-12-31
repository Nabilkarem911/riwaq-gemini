"""Append-only, hash-chained ledger: every step recorded the moment it happens.

Each record carries the hash of the previous one, so silent edits to
history break the chain and are detectable with verify().
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64


def _hash(prev_hash: str, ts: str, kind: str, payload: dict) -> str:
    material = prev_hash + ts + kind + json.dumps(
        payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


class Ledger:
    def __init__(self, path: str | Path = ":memory:"):
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS records (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   ts TEXT NOT NULL,
                   kind TEXT NOT NULL,
                   payload TEXT NOT NULL,
                   prev_hash TEXT NOT NULL,
                   hash TEXT NOT NULL
               )""")
        self._db.commit()

    def append(self, kind: str, payload: dict) -> dict:
        with self._lock:
            row = self._db.execute(
                "SELECT hash FROM records ORDER BY id DESC LIMIT 1").fetchone()
            prev_hash = row["hash"] if row else GENESIS
            ts = datetime.now(timezone.utc).isoformat()
            digest = _hash(prev_hash, ts, kind, payload)
            cursor = self._db.execute(
                "INSERT INTO records (ts, kind, payload, prev_hash, hash) "
                "VALUES (?, ?, ?, ?, ?)",
                (ts, kind, json.dumps(payload, ensure_ascii=False),
                 prev_hash, digest))
            self._db.commit()
            return {"id": cursor.lastrowid, "ts": ts, "kind": kind,
                    "payload": payload, "prev_hash": prev_hash, "hash": digest}

    def all(self, limit: int = 100) -> list[dict]:
        rows = self._db.execute(
            "SELECT * FROM records ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"id": r["id"], "ts": r["ts"], "kind": r["kind"],
                 "payload": json.loads(r["payload"]),
                 "prev_hash": r["prev_hash"], "hash": r["hash"]}
                for r in reversed(rows)]

    def verify(self) -> bool:
        rows = self._db.execute(
            "SELECT * FROM records ORDER BY id ASC").fetchall()
        prev_hash = GENESIS
        for row in rows:
            if row["prev_hash"] != prev_hash:
                return False
            expected = _hash(prev_hash, row["ts"], row["kind"],
                             json.loads(row["payload"]))
            if expected != row["hash"]:
                return False
            prev_hash = row["hash"]
        return True
