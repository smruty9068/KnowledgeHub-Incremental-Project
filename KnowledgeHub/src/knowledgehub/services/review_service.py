"""Application service for human-in-the-loop review decisions."""

from typing import Any

from knowledgehub.repositories.review_repository import ReviewRepository
from knowledgehub.schemas.review import ReviewDecisionRecord, ReviewDecisionRequest
from knowledgehub.workflows.review_flow import HumanReviewFlow


class ReviewService:
    def __init__(self, review_flow: HumanReviewFlow | None = None, review_repo: ReviewRepository | None = None) -> None:
        self.review_flow = review_flow or HumanReviewFlow()
        self.review_repo = review_repo or ReviewRepository()

    def submit_decision(self, request: ReviewDecisionRequest) -> dict[str, Any]:
        return self.review_flow.resume_with_decision(request)

    def list_reviews(self, claim_id: str) -> list[ReviewDecisionRecord]:
        return self.review_repo.list_by_claim(claim_id)
