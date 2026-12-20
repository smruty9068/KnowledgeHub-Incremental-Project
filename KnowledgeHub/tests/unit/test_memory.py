"""Unit tests for conversation memory isolation, summary memory, and case context (Days 34, 37, 40)."""

from pathlib import Path

from knowledgehub.memory.case_context import CaseContextStore
from knowledgehub.memory.conversation import ConversationMemory
from knowledgehub.memory.session_store import SessionStore


def test_session_isolation():
    mem = ConversationMemory()
    mem.add_turn("session-A", "user", "What are the remote-work rules?")
    mem.add_turn("session-A", "assistant", "Analysts get 2 remote days.")
    assert len(mem.get_history("session-A")) == 2
    assert mem.get_history("session-B") == []


def test_session_summary_compression(tmp_path: Path):
    store = SessionStore(store_dir=tmp_path, summary_threshold=4)
    for i in range(6):
        store.append_turn("sess-long", "user", f"Question {i} about theft coverage")
    loaded = store.load_session("sess-long")
    assert loaded["summary"] != ""
    assert len(loaded["turns"]) == 4


def test_case_context_persisted_by_claim_id(tmp_path: Path):
    cases = CaseContextStore(store_dir=tmp_path)
    cases.record_event("CLM-2025-1002", "assessment", {"recommended_payout": 31000.0})
    loaded = cases.get_case("CLM-2025-1002")
    assert loaded["latest_assessment"]["recommended_payout"] == 31000.0
