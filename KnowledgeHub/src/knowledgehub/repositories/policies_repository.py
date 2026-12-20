"""Repository for policies, rate cards, and deterministic coverage rules."""

import json
from pathlib import Path
from typing import Any

from knowledgehub.config.settings import get_settings
from knowledgehub.schemas.claims import PolicyRecord


class PoliciesRepository:
    """Loads structured policy, rate card, and coverage rule data."""

    def __init__(self, db_dir: str | Path | None = None) -> None:
        settings = get_settings()
        self.db_dir = Path(db_dir or settings.synthetic_db_dir)

    def list_policies(self) -> list[PolicyRecord]:
        path = self.db_dir / "policies.json"
        if not path.exists():
            return []
        return [PolicyRecord(**row) for row in json.loads(path.read_text(encoding="utf-8"))]

    def get_policy(self, policy_id: str) -> PolicyRecord | None:
        target = policy_id.strip().upper()
        for policy in self.list_policies():
            if policy.policy_number.upper() == target or policy.document_id.upper() == target:
                return policy
        return None

    def get_rate_card(self) -> dict[str, Any]:
        path = self.db_dir / "rate_card.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def get_coverage_rules(self) -> dict[str, Any]:
        path = self.db_dir / "coverage_rules.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))
