"""Policy specialist worker."""

from typing import Any

from knowledgehub.tools.knowledge import search_knowledge_fn
from knowledgehub.tools.policy import lookup_policy_coverage_fn


class PolicySpecialist:
    name = "policy_specialist"

    def run(
        self,
        policy_id: str,
        peril: str,
        role: str = "adjuster"
    ) -> dict[str, Any]:

        coverage = lookup_policy_coverage_fn(
            policy_id=policy_id,
            peril=peril
        )

        knowledge = search_knowledge_fn(
            query=f"{policy_id} {peril} coverage deductible",
            doc_type="policy",
            role=role,
            top_k=3
        )

        return {
            "specialist": self.name,
            "coverage": coverage,
            "policy_citations": [
                f"{r['source']} (p.{r['page']})"
                for r in knowledge.get("results", [])
            ],
            "passages": knowledge.get("results", [])
        }