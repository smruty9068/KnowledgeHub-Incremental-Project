"""Business tool: get_claim_details (self-contained)."""

import json
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

CLAIMS_FILE = Path(__file__).resolve().parents[3] / "data" / "synthetic_db" / "claims.json"


def get_claim_details_fn(claim_id: str) -> dict[str, Any]:
    claims = json.loads(CLAIMS_FILE.read_text(encoding="utf-8"))
    for claim in claims:
        if str(claim.get("claim_id", "")).upper() == claim_id.strip().upper():
            return {"found": True, "claim": claim}
    return {"found": False, "claim_id": claim_id, "error": f"Claim '{claim_id}' not found."}


@tool("get_claim_details")
def get_claim_details(claim_id: str) -> dict[str, Any]:
    """Retrieve structured claim details for a given claim_id (e.g. CLM-1001)."""
    return get_claim_details_fn(claim_id)
