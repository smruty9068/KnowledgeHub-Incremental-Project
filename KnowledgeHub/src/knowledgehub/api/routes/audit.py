"""FastAPI routes for audit events."""

from fastapi import APIRouter

from knowledgehub.observability.audit import AuditLogger

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_audit_events(entity_id: str | None = None, limit: int = 50):
    return AuditLogger().get_events(entity_id=entity_id, limit=limit)
