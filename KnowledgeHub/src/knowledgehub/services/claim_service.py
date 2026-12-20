"""Application service for claims lookup and assessment workflow."""

from typing import Any

from knowledgehub.repositories.claims_repository import ClaimsRepository
from knowledgehub.schemas.claims import ClaimRecord
from knowledgehub.workflows.review_flow import HumanReviewFlow


class ClaimService:
    def __init__(self, claims_repo: ClaimsRepository | None = None, review_flow: HumanReviewFlow | None = None) -> None:
        self.claims_repo = claims_repo or ClaimsRepository()
        self.review_flow = review_flow or HumanReviewFlow(claims_repo=self.claims_repo)

    def list_claims(self) -> list[ClaimRecord]:
        return self.claims_repo.list_claims()

    def get_claim(self, claim_id: str) -> ClaimRecord | None:
        return self.claims_repo.get_claim(claim_id)

    def assess_claim(self, claim_id: str, role: str = "adjuster") -> dict[str, Any]:
        return self.review_flow.start_assessment(claim_id=claim_id, role=role)
