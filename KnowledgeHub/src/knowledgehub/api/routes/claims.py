"""FastAPI routes for claims and LangGraph HITL claim processing."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from knowledgehub.services.claim_service import ClaimService
from knowledgehub.workflows.review_flow import HumanReviewFlow


router = APIRouter(prefix="/claims", tags=["claims"])


class ApprovalRequest(BaseModel):
    decision: str = "approved"  # approved | rejected


@router.get("")
def list_claims():
    return ClaimService().list_claims()


@router.get("/{claim_id}")
def get_claim(claim_id: str):
    claim = ClaimService().get_claim(claim_id)

    if claim is None:
        raise HTTPException(
            status_code=404,
            detail=f"Claim '{claim_id}' not found."
        )

    return claim


@router.post("/{claim_id}/process")
def process_claim(claim_id: str):
    """Start LangGraph workflow and record audit event."""

    service = ClaimService()

    return service.assess_claim(
        claim_id=claim_id,
        role="adjuster"
    )


@router.post("/{claim_id}/approve")
def approve_claim(claim_id: str, request: ApprovalRequest):
    """Resume LangGraph workflow and record reviewer decision."""

    if request.decision.lower() not in ("approved", "rejected"):
        raise HTTPException(
            status_code=400,
            detail="Decision must be 'approved' or 'rejected'."
        )

    from knowledgehub.schemas.review import ReviewDecisionRequest

    review_request = ReviewDecisionRequest(
        claim_id=claim_id,
        thread_id=claim_id,
        decision=request.decision.upper(),
        reason="Decision submitted through KnowledgeHub HITL review",
        reviewer_id="claims_reviewer"
    )

    review_flow = HumanReviewFlow()

    return review_flow.resume_with_decision(review_request)


@router.post("/{claim_id}/reset-demo")
def reset_demo_claim(claim_id: str):
    """Reset a synthetic claim for repeatable testing."""

    import os

    if os.getenv("KNOWLEDGEHUB_ENABLE_DEMO_RESET") != "1":
        raise HTTPException(
            status_code=403,
            detail="Demo reset is disabled."
        )

    service = ClaimService()

    updated = service.claims_repo.reset_demo_claim(claim_id)

    if updated is None:
        raise HTTPException(
            status_code=404,
            detail=f"Claim '{claim_id}' not found."
        )

    return {
        "claim_id": claim_id,
        "reset": True,
        "claim": updated.model_dump()
    }

@router.get("/{claim_id}/review-status")
def get_review_status(claim_id: str):
    """Check whether a claim has a paused LangGraph review."""

    from knowledgehub.workflows.claim_graph import claim_graph

    cfg = {
        "configurable": {
            "thread_id": f"claim-{claim_id}"
        }
    }

    snapshot = claim_graph.get_state(cfg)

    paused = bool(snapshot.next) if snapshot else False

    return {
        "claim_id": claim_id,
        "paused": paused,
        "status": (
            "awaiting_human_review"
            if paused
            else "not_paused"
        )
    }