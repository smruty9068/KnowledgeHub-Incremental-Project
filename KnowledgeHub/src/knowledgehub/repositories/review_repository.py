"""SQLite-backed repository for human review decisions."""

import sqlite3
from pathlib import Path

from knowledgehub.config.settings import get_settings
from knowledgehub.schemas.review import ReviewDecisionRecord


class ReviewRepository:
    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path or get_settings().sqlite_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS review_decisions (review_id TEXT PRIMARY KEY, claim_id TEXT, thread_id TEXT, reviewer_id TEXT, decision TEXT, reason TEXT, amended_payout REAL, decided_at TEXT)")

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(str(self.db_path))
        c.row_factory = sqlite3.Row
        return c

    def save_decision(self, r: ReviewDecisionRecord) -> ReviewDecisionRecord:
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO review_decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                      (r.review_id, r.claim_id, r.thread_id, r.reviewer_id, r.decision, r.reason, r.amended_payout, r.decided_at))
        return r

    def list_by_claim(self, claim_id: str) -> list[ReviewDecisionRecord]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM review_decisions WHERE claim_id = ? ORDER BY decided_at DESC", (claim_id,)).fetchall()
        return [ReviewDecisionRecord(**dict(r)) for r in rows]
