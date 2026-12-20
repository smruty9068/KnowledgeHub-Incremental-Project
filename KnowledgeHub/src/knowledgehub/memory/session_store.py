"""Persistent session memory with summary compression."""

import json
from pathlib import Path


class SessionStore:
    def __init__(self, store_dir: Path, summary_threshold: int = 4):
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.summary_threshold = summary_threshold

    def append_turn(self, session_id: str, role: str, content: str):
        session = self.load_session(session_id)

        session["turns"].append({
            "role": role,
            "content": content
        })

        if len(session["turns"]) > self.summary_threshold:
            oldest = session["turns"].pop(0)

            session["summary"] += (
                f"{oldest['role']}: {oldest['content']}\n"
            )

        file_path = self.store_dir / f"{session_id}.json"

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(session, f, indent=4)

    def load_session(self, session_id: str) -> dict:
        file_path = self.store_dir / f"{session_id}.json"

        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)

        return {
            "summary": "",
            "turns": []
        }