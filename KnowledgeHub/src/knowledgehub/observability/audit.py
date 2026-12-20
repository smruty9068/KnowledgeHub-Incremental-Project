"""Audit logging service for tool calls, workflow transitions, and review decisions."""

import uuid
from typing import Any

from knowledgehub.repositories.audit_repository import AuditRepository


class AuditLogger:
    """High-level audit helper backed by AuditRepository."""

    def __init__(self, repo: AuditRepository | None = None) -> None:
        self.repo = repo or AuditRepository()

    def log_event(
        self,
        actor: str,
        event_type: str,
        outcome: str,
        entity_id: str | None = None,
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        req_id = request_id or str(uuid.uuid4())
        return self.repo.append_event(
            request_id=req_id,
            actor=actor,
            event_type=event_type,
            outcome=outcome,
            entity_id=entity_id,
            details=details,
        )

    def get_events(self, entity_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        return self.repo.list_events(entity_id=entity_id, limit=limit)
