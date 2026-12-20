"""Evidence specialist worker."""

from typing import Any

from knowledgehub.tools.claims import get_claim_details_fn
from knowledgehub.tools.estimates import (
    calculate_repair_estimate_fn,
    calculate_indicative_estimate_fn,
)
from knowledgehub.tools.knowledge import search_knowledge_fn


class EvidenceSpecialist:
    name = "evidence_specialist"

    def run(
        self,
        claim_id: str,
        deductible: float = 2000.0,
        role: str = "adjuster",
    ) -> dict[str, Any]:

        # ----------------------------------------------------
        # 1. RETRIEVE CLAIM DETAILS
        # ----------------------------------------------------

        res = get_claim_details_fn(claim_id=claim_id)

        if not res.get("found"):
            return {
                "specialist": self.name,
                "found": False,
                "error": res.get("error"),
            }

        claim = res["claim"]

        # ----------------------------------------------------
        # 2. EXTRACT CLAIM INFORMATION
        # ----------------------------------------------------

        dmg = float(
            claim.get("estimated_damage_amount", 0.0)
        )

        dtype = str(
            claim.get("damage_type", "body")
        )

        vehicle_type = str(
            claim.get("vehicle_type", "")
        )

        severity = str(
            claim.get("severity", "")
        )

        # ----------------------------------------------------
        # 3. EXISTING REPAIR ESTIMATION
        # ----------------------------------------------------

        # Preserved for compatibility with existing workflows.
        # Legacy repair estimate: validate before calling the tool.
        # Do not fabricate a capped estimate when labor hours exceed
        # the tool's supported maximum.

        labor_hours = max(
            1.0,
            round(dmg * 0.4 / 95.0, 2),
        )

        if labor_hours > 500:
            est = {
                "available": False,
                "reason": (
                    "Legacy repair estimate unavailable: "
                    "calculated labor hours exceed the "
                    "supported maximum of 500."
                ),
            }
        else:
            est = calculate_repair_estimate_fn(
                labor_hours=labor_hours,
                labor_type=(
                    "glass"
                    if "windscreen" in dtype.lower()
                    or "glass" in dtype.lower()
                    else "body"
                ),
                parts_cost=round(dmg * 0.5, 2),
                deductible=deductible,
            )
        # ----------------------------------------------------
        # 4. INDICATIVE ESTIMATE USING RATE CARD
        # ----------------------------------------------------

        indicative = calculate_indicative_estimate_fn(
            damage_type=dtype,
            vehicle_type=vehicle_type,
            severity=severity,
        )

        # ----------------------------------------------------
        # 5. RETRIEVE RELEVANT SOP DOCUMENTS
        # ----------------------------------------------------

        sops = search_knowledge_fn(
            query=f"{dtype} {claim_id} SOP",
            doc_type="sop",
            role=role,
            top_k=2,
        )

        # ----------------------------------------------------
        # 6. RETURN SPECIALIST FINDINGS
        # ----------------------------------------------------

        return {
            "specialist": self.name,
            "found": True,
            "claim": claim,

            # Existing calculation
            "estimate": est,

            # New rate-card-based calculation
            "indicative_estimate": indicative,

            # Supporting SOP citations
            "sop_citations": [
                f"{r['source']} (p.{r['page']})"
                for r in sops.get("results", [])
            ],
        }