"""Append-only SHA-256 hash-chained SQLite audit ledger."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64


def _h(prev: str, sid: int, et: str, pj: str, ts: str) -> str:
    return hashlib.sha256(f"{prev}|{sid}|{et}|{pj}|{ts}".encode("utf-8")).hexdigest()


class AuditLedger:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ledger_events (
                seq_id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_utc TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                entry_hash TEXT NOT NULL
            )
            """
        )
        conn.commit()
        conn.close()

    def reset(self) -> None:
        if self.db_path.exists():
            self.db_path.unlink()
        self.__init__(self.db_path)

    def append(self, event_type: str, payload: dict[str, Any], created_utc: str | None = None) -> str:
        ts = created_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        pj = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        conn = sqlite3.connect(str(self.db_path))
        cur = conn.cursor()
        last = cur.execute("SELECT seq_id, entry_hash FROM ledger_events ORDER BY seq_id DESC LIMIT 1").fetchone()
        sid, prev = (1, GENESIS_HASH) if last is None else (int(last[0]) + 1, str(last[1]))
        eh = _h(prev, sid, event_type, pj, ts)
        cur.execute(
            "INSERT INTO ledger_events (seq_id, event_type, payload_json, created_utc, prev_hash, entry_hash) VALUES (?, ?, ?, ?, ?, ?)",
            (sid, event_type, pj, ts, prev, eh),
        )
        conn.commit()
        conn.close()
        return eh

    def verify(self) -> dict[str, Any]:
        conn = sqlite3.connect(str(self.db_path))
        rows = conn.execute(
            "SELECT seq_id, event_type, payload_json, created_utc, prev_hash, entry_hash FROM ledger_events ORDER BY seq_id ASC"
        ).fetchall()
        conn.close()
        prev = GENESIS_HASH
        for r in rows:
            sid, et, pj, ts, ph, eh = int(r[0]), str(r[1]), str(r[2]), str(r[3]), str(r[4]), str(r[5])
            if ph != prev:
                return {"valid": False, "rows": len(rows), "broken_seq_id": sid, "reason": "prev_hash_mismatch"}
            if eh != _h(ph, sid, et, pj, ts):
                return {"valid": False, "rows": len(rows), "broken_seq_id": sid, "reason": "entry_hash_mismatch"}
            prev = eh
        return {"valid": True, "rows": len(rows), "head_hash": prev}
