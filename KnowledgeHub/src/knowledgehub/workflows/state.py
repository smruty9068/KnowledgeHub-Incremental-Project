"""Typed LangGraph state with explicit accumulation reducers (Day 36)."""

import operator
from typing import Annotated, Any, TypedDict


class ClaimWorkflowState(TypedDict, total=False):
    """Execution state for a single claim assessment workflow run."""

    claim_id: str
    session_id: str
    role: str
    steps_log: Annotated[list[str], operator.add]  # Accumulating reducer
    assessment: dict[str, Any]  # Replacement field
    route: str  # Replacement field: auto_approve | human_review | siu_hold
    status: str  # Replacement field: IN_PROGRESS | AWAITING_HUMAN_REVIEW | APPROVED | REJECTED | AMENDED | SIU_HOLD
    human_decision: dict[str, Any] | None
    final_payout: float
    step_count: int
    max_steps: int
