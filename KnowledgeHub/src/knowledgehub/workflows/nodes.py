"""LangGraph node functions."""

from typing import Any

from langgraph.types import interrupt

from knowledgehub.agents.assessment_coordinator import AssessmentCoordinator
from knowledgehub.workflows.state import ClaimWorkflowState


def intake_node(state: ClaimWorkflowState) -> dict[str, Any]:
    return {"steps_log": [f"intake: {state['claim_id']}"], "status": "IN_PROGRESS", "step_count": state.get("step_count", 0) + 1}


def assess_claim_node(state: ClaimWorkflowState) -> dict[str, Any]:
    a = AssessmentCoordinator().assess_claim(claim_id=state["claim_id"], role=state.get("role", "adjuster"))
    return {"assessment": a.model_dump(), "route": a.route, "final_payout": a.recommended_payout,
            "steps_log": [f"assess: {a.route}"], "step_count": state.get("step_count", 0) + 1}


def human_review_node(state: ClaimWorkflowState) -> dict[str, Any]:
    a = state.get("assessment", {})
    payload = interrupt({"claim_id": state["claim_id"], "recommended_payout": a.get("recommended_payout", 0.0), "rationale": a.get("rationale", "")})
    dec = str(payload.get("decision", "REJECTED")).upper()
    payout = float(payload.get("amended_payout") if dec == "AMENDED" and payload.get("amended_payout") is not None else (0.0 if dec == "REJECTED" else a.get("recommended_payout", 0.0)))
    return {"human_decision": payload, "status": dec, "final_payout": payout, "steps_log": [f"review: {dec}"], "step_count": state.get("step_count", 0) + 1}


def siu_hold_node(state: ClaimWorkflowState) -> dict[str, Any]:
    return {"status": "SIU_HOLD", "final_payout": 0.0, "steps_log": ["siu_hold"], "step_count": state.get("step_count", 0) + 1}


def auto_approve_node(state: ClaimWorkflowState) -> dict[str, Any]:
    payout = float(state.get("assessment", {}).get("recommended_payout", 0.0))
    return {"status": "APPROVED", "final_payout": payout, "steps_log": ["auto_approve"], "step_count": state.get("step_count", 0) + 1}
