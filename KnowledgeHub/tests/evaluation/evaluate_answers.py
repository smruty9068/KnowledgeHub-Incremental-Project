"""Answer grounding and tool-selection evaluation suite (Day 40)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from knowledgehub.config.settings import get_settings
from knowledgehub.services.knowledge_service import KnowledgeService
from knowledgehub.tools.claims import get_claim_details_fn
from knowledgehub.tools.estimates import calculate_repair_estimate_fn
from knowledgehub.tools.policy import lookup_policy_coverage_fn


def evaluate_answers_and_tools() -> dict[str, int]:
    settings = get_settings()
    svc = KnowledgeService()
    svc.ingest_all()

    golden = json.loads((settings.data_dir / "evaluation" / "rag_golden_questions.json").read_text(encoding="utf-8"))
    rag_ok = sum(
        1 for q in golden
        if (svc.ask(q["question"], session_id=f"eval-{q['id']}", role="adjuster").sufficient_context == q["answerable"])
    )

    tools = json.loads((settings.data_dir / "evaluation" / "tool_test_cases.json").read_text(encoding="utf-8"))
    tool_ok = 0
    for tc in tools:
        if tc["tool"] == "get_claim_details" and get_claim_details_fn(**tc["args"]).get("claim", {}).get("status") == tc["expected_status"]:
            tool_ok += 1
        elif tc["tool"] == "lookup_policy_coverage" and lookup_policy_coverage_fn(**tc["args"]).get("coverage", {}).get("is_covered") == tc["expected_covered"]:
            tool_ok += 1
        elif tc["tool"] == "calculate_repair_estimate" and calculate_repair_estimate_fn(**tc["args"])["net_payout"] == tc["expected_net_payout"]:
            tool_ok += 1

    return {"rag_passed": rag_ok, "rag_total": len(golden), "tool_passed": tool_ok, "tool_total": len(tools)}


if __name__ == "__main__":
    print(json.dumps(evaluate_answers_and_tools(), indent=2))
