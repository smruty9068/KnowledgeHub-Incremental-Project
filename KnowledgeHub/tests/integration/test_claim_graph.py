"""Integration test for LangGraph HITL claim processing."""

from knowledgehub.workflows.claim_graph import approve_claim_process, start_claim_process


def test_claim_graph_hitl_process_and_approve():
    started = start_claim_process("CLM-1001")
    assert started["paused"] is True
    resumed = approve_claim_process("CLM-1001", decision="approved")
    assert resumed["paused"] is False
    assert resumed["final_status"] == "approved"
