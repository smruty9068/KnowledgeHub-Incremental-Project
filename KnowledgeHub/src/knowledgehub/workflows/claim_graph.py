"""Simple LangGraph claim processing workflow with Human-in-the-Loop (HITL) approval."""

from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from knowledgehub.repositories.claims_repository import ClaimsRepository
from knowledgehub.tools.claims import get_claim_details_fn
from knowledgehub.tools.policy import lookup_policy_coverage_fn


class ClaimState(TypedDict, total=False):
    claim_id: str
    claim: dict[str, Any]
    policy_covered: bool
    policy_reason: str
    human_decision: str
    final_status: str


def load_claim_node(state: ClaimState) -> dict[str, Any]:
    res = get_claim_details_fn(state["claim_id"])
    if not res.get("found"):
        return {"claim": {}, "final_status": "not_found"}
    return {"claim": res["claim"]}


def policy_check_node(state: ClaimState) -> dict[str, Any]:
    claim = state.get("claim", {})
    if not claim:
        return {"policy_covered": False, "policy_reason": "Claim not found"}
    res = lookup_policy_coverage_fn(claim["policy_number"], claim.get("damage_type", "collision"))
    cov = res.get("coverage", {})
    return {"policy_covered": bool(cov.get("is_covered", False)), "policy_reason": cov.get("reason", "")}


def human_approval_node(state: ClaimState) -> dict[str, Any]:
    decision = interrupt({
        "claim_id": state["claim_id"],
        "policy_covered": state.get("policy_covered", False),
        "policy_reason": state.get("policy_reason", ""),
        "message": "Approve or reject this claim.",
    })
    return {"human_decision": str(decision).lower()}


def update_claim_node(state: ClaimState) -> dict[str, Any]:
    decision = state.get("human_decision", "rejected")
    new_status = "approved" if decision == "approved" else "rejected"
    ClaimsRepository().update_status(state["claim_id"], new_status)
    return {"final_status": new_status}


def build_claim_graph():
    graph = StateGraph(ClaimState)
    graph.add_node("load_claim", load_claim_node)
    graph.add_node("policy_check", policy_check_node)
    graph.add_node("human_approval", human_approval_node)
    graph.add_node("update_claim", update_claim_node)

    graph.add_edge(START, "load_claim")
    graph.add_edge("load_claim", "policy_check")
    graph.add_edge("policy_check", "human_approval")
    graph.add_edge("human_approval", "update_claim")
    graph.add_edge("update_claim", END)
    return graph.compile(checkpointer=MemorySaver())


claim_graph = build_claim_graph()


def start_claim_process(claim_id: str) -> dict[str, Any]:
    cfg = {"configurable": {"thread_id": f"claim-{claim_id}"}}
    claim_graph.invoke({"claim_id": claim_id}, config=cfg)
    snap = claim_graph.get_state(cfg)
    return {"claim_id": claim_id, "paused": bool(snap.next), "pending_approval": snap.tasks[0].interrupts[0].value if snap.tasks else None}


def approve_claim_process(claim_id: str, decision: str = "approved") -> dict[str, Any]:
    cfg = {"configurable": {"thread_id": f"claim-{claim_id}"}}
    result = claim_graph.invoke(Command(resume=decision), config=cfg)
    return {"claim_id": claim_id, "paused": False, "final_status": result.get("final_status")}
