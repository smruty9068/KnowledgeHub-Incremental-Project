"""Conditional routing functions for the claim workflow graph."""

from knowledgehub.workflows.state import ClaimWorkflowState


def route_after_assessment(state: ClaimWorkflowState) -> str:
    """Route to auto_approve, human_review, or siu_hold; enforce max_steps."""
    if int(state.get("step_count", 0)) >= int(state.get("max_steps", 10)):
        return "human_review"
    route = state.get("route", "human_review")
    if route in ("auto_approve", "human_review", "siu_hold"):
        return route
    return "human_review"
