"""Assessment coordinator and bounded research orchestrator."""

from concurrent.futures import ThreadPoolExecutor

from knowledgehub.agents.evidence_specialist import EvidenceSpecialist
from knowledgehub.agents.policy_specialist import PolicySpecialist
from knowledgehub.repositories.policies_repository import PoliciesRepository
from knowledgehub.schemas.assessment import (
    PreliminaryAssessment,
    ResearchSynthesis,
)
from knowledgehub.tools.knowledge import search_knowledge_fn


class AssessmentCoordinator:

    def __init__(self) -> None:
        self.policy_specialist = PolicySpecialist()
        self.evidence_specialist = EvidenceSpecialist()
        self.policies_repo = PoliciesRepository()

    # ========================================================
    # 1. MULTI-AGENT CLAIM ASSESSMENT
    # ========================================================

    def assess_claim(
        self,
        claim_id: str,
        role: str = "adjuster",
    ) -> PreliminaryAssessment:

        # ----------------------------------------------------
        # STEP 1: EVIDENCE SPECIALIST
        # ----------------------------------------------------

        ev = self.evidence_specialist.run(
            claim_id=claim_id,
            role=role,
        )

        if not ev.get("found"):

            return PreliminaryAssessment(
                claim_id=claim_id,
                policy_id="UNKNOWN",
                is_covered=False,
                recommended_payout=0.0,
                indicative_estimate=None,
                requires_human_review=True,
                route="human_review",
                review_status="needs_review",
                rationale=ev.get("error", "Not found"),
            )

        # ----------------------------------------------------
        # STEP 2: EXTRACT CLAIM INFORMATION
        # ----------------------------------------------------

        claim = ev["claim"]

        policy_id = str(
            claim.get("policy_number", "UNKNOWN")
        )

        peril = str(
            claim.get("damage_type", "collision")
        )

        dmg = float(
            claim.get("estimated_damage_amount", 0.0)
        )

        # ----------------------------------------------------
        # STEP 3: READ RATE-CARD INDICATIVE ESTIMATE
        # ----------------------------------------------------

        # Evidence Specialist already calculates this using
        # calculate_indicative_estimate_fn() and rate_card.json.

        repair_result = ev.get(
            "indicative_estimate",
            {},
        )

        if (
            isinstance(repair_result, dict)
            and repair_result.get("found") is True
        ):

            indicative_estimate = float(
                repair_result["indicative_estimate"]
            )

        else:

            indicative_estimate = None

        # ----------------------------------------------------
        # STEP 4: POLICY SPECIALIST
        # ----------------------------------------------------

        pol = self.policy_specialist.run(
            policy_id=policy_id,
            peril=peril,
            role=role,
        )

        cov = pol["coverage"].get(
            "coverage",
            {},
        )

        is_covered = bool(
            cov.get("is_covered", False)
        )

        deductible = float(
            cov.get("deductible", 2000.0)
        )

        # ----------------------------------------------------
        # STEP 5: EXISTING PAYOUT CALCULATION
        # ----------------------------------------------------

        # Preserved for compatibility with existing workflows.
        # This is different from the indicative repair estimate.

        payout = (
            max(
                0.0,
                round(dmg - deductible, 2),
            )
            if is_covered
            else 0.0
        )

        # ----------------------------------------------------
        # STEP 6: HUMAN REVIEW ROUTING
        # ----------------------------------------------------

        hitl = (
            payout > 10000.0
            or not is_covered
        )

        route = (
            "human_review"
            if hitl
            else "auto_approve"
        )

        # ----------------------------------------------------
        # STEP 7: AI REVIEW STATUS
        # ----------------------------------------------------

        if not pol["coverage"].get("found", False):

            review_status = "needs_review"

        elif not cov.get("is_active", False):

            review_status = "needs_review"

        elif claim.get("evidence_missing", []):

            review_status = "needs_more_information"

        else:

            review_status = "ready_for_human_review"

        # ----------------------------------------------------
        # STEP 8: COMBINE SUPPORTING CITATIONS
        # ----------------------------------------------------

        citations = list(
            dict.fromkeys(
                pol["policy_citations"]
                + ev["sop_citations"]
            )
        )

        # ----------------------------------------------------
        # STEP 9: FINAL PRELIMINARY ASSESSMENT
        # ----------------------------------------------------

        return PreliminaryAssessment(
            claim_id=claim_id,
            policy_id=policy_id,
            is_covered=is_covered,

            # Existing insurance payout
            recommended_payout=payout,

            # New rate-card-based repair estimate
            indicative_estimate=indicative_estimate,

            total_loss=False,
            siu_referral=False,
            requires_human_review=hitl,
            route=route,
            review_status=review_status,

            rationale=(
                f"Covered={is_covered}, "
                f"Damage={dmg}, "
                f"Payout={payout}, "
                f"IndicativeEstimate={indicative_estimate}"
            ),

            citations=citations,
        )

    # ========================================================
    # 2. BOUNDED RESEARCH WORKFLOW
    # ========================================================

    def run_bounded_research(
        self,
        question: str,
        role: str = "adjuster",
    ) -> ResearchSynthesis:

        subs = [
            f"{question} policy coverage",
            f"{question} SOP approval",
        ]

        with ThreadPoolExecutor(max_workers=2) as pool:

            branches = list(
                pool.map(
                    lambda q: (
                        q,
                        search_knowledge_fn(
                            query=q,
                            role=role,
                            top_k=3,
                        ).get("results", []),
                    ),
                    subs,
                )
            )

        findings = [
            {
                "sub_question": q,
                "source": (
                    f"{r['source']} "
                    f"(p.{r['page']})"
                ),
                "excerpt": r["text"][:200],
            }
            for q, hits in branches
            for r in hits
        ]

        missing = [
            f"No evidence for: {q}"
            for q, hits in branches
            if not hits
        ]

        return ResearchSynthesis(
            question=question,
            sub_questions=subs,
            findings=findings,
            missing_evidence=missing,
            summary=f"Found {len(findings)} items.",
        )