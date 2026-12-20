"""SQLite-backed audit trail repository."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from knowledgehub.config.settings import get_settings


class AuditRepository:
    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path or get_settings().sqlite_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS audit_events (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, request_id TEXT, actor TEXT, event_type TEXT, entity_id TEXT, outcome TEXT, details_json TEXT)")

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(str(self.db_path))
        c.row_factory = sqlite3.Row
        return c

    def append_event(self, request_id: str, actor: str, event_type: str, outcome: str, entity_id: str | None = None, details: dict[str, Any] | None = None) -> dict[str, Any]:
        ts = datetime.now(timezone.utc).isoformat()
        with self._conn() as c:
            c.execute("INSERT INTO audit_events (timestamp, request_id, actor, event_type, entity_id, outcome, details_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                      (ts, request_id, actor, event_type, entity_id, outcome, json.dumps(details or {}, default=str)))
        return {"timestamp": ts, "request_id": request_id, "actor": actor, "event_type": event_type, "entity_id": entity_id, "outcome": outcome, "details": details or {}}

    def list_events(self, entity_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        q = "SELECT * FROM audit_events WHERE entity_id = ? ORDER BY id DESC LIMIT ?" if entity_id else "SELECT * FROM audit_events ORDER BY id DESC LIMIT ?"
        args = (entity_id, limit) if entity_id else (limit,)
        with self._conn() as c:
            rows = c.execute(q, args).fetchall()
        return [{**dict(r), "details": json.loads(r["details_json"])} for r in rows]
