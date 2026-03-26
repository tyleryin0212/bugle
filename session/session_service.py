import uuid
from datetime import datetime, timezone

from puzzle.models import Difficulty
from .models import SessionState, Message
from typing import Final

_PROMPT_LIMIT: Final[int] = 5

def _midnight_utc() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(hour=23, minute=59, second=59, microsecond=0)

class SessionService:
    def __init__(self):
        self._sessions: dict[str, SessionState] = {}

    def create_session(self, puzzle_id: str, mode: Difficulty) -> SessionState:
        now = datetime.now(timezone.utc)
        session = SessionState(
            session_id=str(uuid.uuid4()),
            puzzle_id=puzzle_id,
            mode=mode,
            started_at=now,
            expires_at=_midnight_utc(),
        )
        self._sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> SessionState:
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError("Session not found")
        return session

    def increment_prompt_count(self, session_id: str) -> SessionState:
        session = self.get_session(session_id)
        session.prompt_count += 1
        self._sessions[session_id] = session
        return session

    def increment_hint_count(self, session_id: str) -> SessionState:
        session = self.get_session(session_id)
        session.hint_count += 1
        self._sessions[session_id] = session
        return session
    
    def add_user_message(self, session_id: str, content: str) -> SessionState:
        session = self.get_session(session_id)
        session.messages.append(Message(role="user", content=content))
        self._sessions[session_id] = session
        return session

    def add_agent_message(self, session_id: str, content: str) -> SessionState:
        session = self.get_session(session_id)
        session.messages.append(Message(role="assistant", content=content))
        self._sessions[session_id] = session
        return session


    def mark_solved(self, session_id: str) -> SessionState:
        session = self.get_session(session_id)
        session.status = "solved"
        self._sessions[session_id] = session
        return session
    
    def mark_expired(self, session_id: str) -> SessionState:
        session = self.get_session(session_id)
        session.status = "expired"
        self._sessions[session_id] = session
        return session

    def reveal_hint(self, session_id: str, hint_index: int) -> SessionState:
        session = self.get_session(session_id)
        if hint_index not in session.revealed_hints:
            session.revealed_hints.append(hint_index)
            self._sessions[session_id] = session
        return session

    def push_trail(self, session_id: str, entry: str) -> SessionState:
        session = self.get_session(session_id)
        session.trail.append(entry)
        self._sessions[session_id] = session
        return session

    def has_remaining_prompts(self, session_id: str, max_prompts: int = _PROMPT_LIMIT) -> bool:
        session = self.get_session(session_id)
        return session.prompt_count < max_prompts