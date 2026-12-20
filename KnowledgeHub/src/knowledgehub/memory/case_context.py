"""Persistent case context memory."""

import json
from pathlib import Path


class CaseContextStore:
    def __init__(self, store_dir: Path):
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)

    def record_event(self, claim_id: str, event_type: str, data: dict):
        case = self.get_case(claim_id)

        case[f"latest_{event_type}"] = data

        file_path = self.store_dir / f"{claim_id}.json"

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(case, f, indent=4)

    def get_case(self, claim_id: str) -> dict:
        file_path = self.store_dir / f"{claim_id}.json"

        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)

        return {}