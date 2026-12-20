"""Simple in-memory per-session conversation history."""

from dataclasses import dataclass


@dataclass
class ConversationTurn:
    role: str
    content: str


class ConversationMemory:
    """Stores all turns per session_id in memory."""

    def __init__(self) -> None:
        self.sessions: dict[str, list[ConversationTurn]] = {}
        #stores the session_id as a string
        #To store separate conversation histories for different users or sessions.

    def add_turn(self, session_id: str, role: str, content: str) -> None:
        self.sessions.setdefault(session_id, []).append(ConversationTurn(role=role, content=content))
        #Adding message to that list, if the session_id exists then just append to that list else create new []

    def get_history(self, session_id: str) -> list[ConversationTurn]:
        return list(self.sessions.get(session_id, []))
        #returning the list of the histories for a session_id, if session_id is present else []

    def format_history(self, session_id: str) -> str:
        return "\n".join(f"{t.role}: {t.content}" for t in self.get_history(session_id))
        #converts the stored msg into readable text, from the history we are taking the session_id.

    def clear_session(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)
        #it is deleting the session_id from the history, if session_id is present else None. It won't throw any error.