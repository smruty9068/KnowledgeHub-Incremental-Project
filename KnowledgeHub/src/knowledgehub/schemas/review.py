"""Human-in-the-loop review schemas."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class ReviewDecisionRequest(BaseModel):
    """Payload to approve, reject, or amend a paused claim."""

    claim_id: str
    thread_id: str
    reviewer_id: str
    decision: Literal["APPROVED", "REJECTED", "AMENDED"]
    reason: str = Field(..., min_length=3)
    amended_payout: float | None = Field(default=None, ge=0)


class ReviewDecisionRecord(BaseModel):
    """Persisted human review decision."""

    review_id: str
    claim_id: str
    thread_id: str
    reviewer_id: str
    decision: Literal["APPROVED", "REJECTED", "AMENDED"]
    reason: str
    amended_payout: float | None = None
    decided_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
