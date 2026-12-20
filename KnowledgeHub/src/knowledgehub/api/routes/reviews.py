"""FastAPI routes for human review decisions."""

from fastapi import APIRouter, HTTPException

from knowledgehub.schemas.review import ReviewDecisionRequest
from knowledgehub.services.review_service import ReviewService

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.post("/decide")
def submit_review_decision(request: ReviewDecisionRequest):
    try:
        return ReviewService().submit_decision(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{claim_id}")
def list_claim_reviews(claim_id: str):
    return ReviewService().list_reviews(claim_id)
