"""Preliminary assessment and research synthesis schemas."""

from pydantic import BaseModel, Field


class PreliminaryAssessment(BaseModel):
    """Structured output of claim assessment workflow."""

    claim_id: str
    policy_id: str
    is_covered: bool

    # Existing payout calculation
    recommended_payout: float

    # New rate-card-based repair estimate
    indicative_estimate: float | None = None

    total_loss: bool = False
    siu_referral: bool = False
    requires_human_review: bool = False

    route: str = "auto_approve"
    review_status: str = ""

    rationale: str = ""
    citations: list[str] = Field(default_factory=list)


class ResearchSynthesis(BaseModel):
    """Structured synthesis for multi-source bounded research."""

    question: str
    sub_questions: list[str] = Field(default_factory=list)
    findings: list[dict[str, str]] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    summary: str = ""