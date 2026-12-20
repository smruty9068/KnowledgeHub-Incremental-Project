"""Integration test for HumanReviewFlow interrupt/resume and audit persistence."""

from pathlib import Path

from knowledgehub.observability.audit import AuditLogger
from knowledgehub.repositories.audit_repository import AuditRepository
from knowledgehub.repositories.claims_repository import ClaimsRepository
from knowledgehub.repositories.review_repository import ReviewRepository
from knowledgehub.schemas.review import ReviewDecisionRequest
from knowledgehub.workflows.review_flow import HumanReviewFlow


def test_human_review_interrupt_and_resume(tmp_path: Path):
    db_path = tmp_path / "test_app.db"
    flow = HumanReviewFlow(
        review_repo=ReviewRepository(db_path=db_path),
        claims_repo=ClaimsRepository(),
        audit_logger=AuditLogger(repo=AuditRepository(db_path=db_path)),
    )

    started = flow.start_assessment(claim_id="CLM-1001", role="adjuster")
    assert started["paused"] is True

    resumed = flow.resume_with_decision(
        ReviewDecisionRequest(
            claim_id="CLM-1001",
            thread_id="claim-CLM-1001",
            reviewer_id="REV-SARAH",
            decision="APPROVED",
            reason="Verified claim details.",
        )
    )
    assert resumed["paused"] is False
    assert resumed["final_status"] == "approved"
    assert len(flow.review_repo.list_by_claim("CLM-1001")) == 1
    assert len(flow.audit_logger.get_events(entity_id="CLM-1001")) >= 2
