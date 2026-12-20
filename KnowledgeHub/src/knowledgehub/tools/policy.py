"""Business tool: lookup_policy_coverage (self-contained)."""

import json
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

POLICIES_FILE = Path(__file__).resolve().parents[3] / "data" / "synthetic_db" / "policies.json"


def lookup_policy_coverage_fn(policy_id: str, peril: str) -> dict[str, Any]:  # peril is basically the event or risk causing damage (accident,fire,theft,flood etc)
    policies = json.loads(POLICIES_FILE.read_text(encoding="utf-8"))          #json.loads() -- converts the json string to python dict/list
    target = policy_id.strip().upper()
    for p in policies:
        if str(p.get("policy_number", "")).upper() == target or str(p.get("document_id", "")).upper() == target:
            active = str(p.get("status", "")).upper() == "ACTIVE"  #stores a boolean value
            covered = active and str(p.get("policy_type", "")).lower() != "third_party_only"  #checking if the policy is active and it is not "third_party_only"
            return {
                "found": True,
                "coverage": {
                    "policy_id": p["policy_number"],
                    "peril": peril,
                    "is_active": active,
                    "is_covered": covered,
                    "deductible": p.get("deductible_inr", 0.0),
                    "coverage_limit": p.get("insured_declared_value", 0.0),
                    "reason": f"Policy {p['policy_number']} ({p.get('policy_type')}) status={p.get('status')}, covered={covered}.",
                },
            }
    return {"found": False, "policy_id": policy_id, "error": f"Policy '{policy_id}' not found."}


@tool("lookup_policy_coverage")
def lookup_policy_coverage(policy_id: str, peril: str) -> dict[str, Any]:
    """Check whether a policy is active and covers the specified peril."""
    return lookup_policy_coverage_fn(policy_id, peril)
