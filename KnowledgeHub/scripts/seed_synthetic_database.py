"""Verify and seed synthetic database SQLite tables from JSON fixtures."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from knowledgehub.observability.audit import AuditLogger
from knowledgehub.repositories.claims_repository import ClaimsRepository
from knowledgehub.repositories.policies_repository import PoliciesRepository
from knowledgehub.repositories.review_repository import ReviewRepository


def main() -> None:
    claims_repo = ClaimsRepository()
    policies_repo = PoliciesRepository()
    ReviewRepository()
    audit = AuditLogger()

    claims = claims_repo.list_claims()
    policies = policies_repo.list_policies()
    audit.log_event(
        actor="seed_script",
        event_type="synthetic_db_seeded",
        outcome="SUCCESS",
        details={"claims_count": len(claims), "policies_count": len(policies)},
    )
    print(f"Seeded SQLite and verified {len(claims)} claims and {len(policies)} policies.")


if __name__ == "__main__":
    main()
