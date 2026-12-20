"""Repository for structured claim records."""

import json
from pathlib import Path

from knowledgehub.config.settings import get_settings
from knowledgehub.schemas.claims import ClaimRecord


class ClaimsRepository:
    """Loads and updates claim records from the synthetic JSON store."""

    def __init__(self, claims_path: str | Path | None = None) -> None:
        settings = get_settings()
        self.claims_path = Path(claims_path or (settings.synthetic_db_dir / "claims.json"))

    def _load_all(self) -> list[dict]:
        if not self.claims_path.exists():
            return []
        return json.loads(self.claims_path.read_text(encoding="utf-8"))

    def list_claims(self) -> list[ClaimRecord]:
        return [ClaimRecord(**row) for row in self._load_all()]

    def get_claim(self, claim_id: str) -> ClaimRecord | None:
        target = claim_id.strip().upper()
        for row in self._load_all():
            if str(row.get("claim_id", "")).upper() == target:
                return ClaimRecord(**row)
        return None

    def update_status(self, claim_id: str, new_status: str) -> ClaimRecord | None:
        rows = self._load_all()
        target = claim_id.strip().upper()
        updated: ClaimRecord | None = None
        for row in rows:
            if str(row.get("claim_id", "")).upper() == target:
                row["claim_status"] = new_status
                updated = ClaimRecord(**row)
                break
        if updated is not None:
            self.claims_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        return updated



    def reset_demo_claim(self, claim_id: str) -> ClaimRecord | None:
        """Reset one synthetic claim to its pre-review status."""

        target = claim_id.strip().upper()

        rows = self._load_all()

        updated = None

        for row in rows:
            if str(row.get("claim_id", "")).upper() == target:

                row["claim_status"] = "submitted"

                updated = ClaimRecord(**row)
                break

        if updated is not None:
            self.claims_path.write_text(
                json.dumps(rows, indent=2),
                encoding="utf-8"
            )

        return updated