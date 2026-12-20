"""Pause/resume human review workflow manager."""

import uuid
from typing import Any

from knowledgehub.observability.audit import AuditLogger
from knowledgehub.repositories.claims_repository import ClaimsRepository
from knowledgehub.repositories.review_repository import ReviewRepository
from knowledgehub.schemas.review import ReviewDecisionRecord, ReviewDecisionRequest
from knowledgehub.workflows.claim_graph import approve_claim_process, start_claim_process


class HumanReviewFlow:
    def __init__(self, review_repo=None, claims_repo=None, audit_logger=None) -> None:
        self.review_repo = review_repo or ReviewRepository()
        self.claims_repo = claims_repo or ClaimsRepository()
        self.audit_logger = audit_logger or AuditLogger()

    def start_assessment(self, claim_id: str, role: str = "adjuster") -> dict[str, Any]:
        res = start_claim_process(claim_id)
        self.audit_logger.log_event(actor=role, event_type="workflow_started", outcome="AWAITING_HUMAN_REVIEW", entity_id=claim_id)
        return res

    def resume_with_decision(self, request: ReviewDecisionRequest) -> dict[str, Any]:
        resumed = approve_claim_process(request.claim_id, decision=request.decision.lower())
        rec = ReviewDecisionRecord(review_id=f"REV-{uuid.uuid4().hex[:8].upper()}", **request.model_dump())
        self.review_repo.save_decision(rec)
        self.audit_logger.log_event(actor=request.reviewer_id, event_type="human_review_decision", outcome=request.decision, entity_id=request.claim_id)
        return {**resumed, "review_record": rec.model_dump()}
