import uuid

from puzzle.models import Difficulty
from .models import SessionState, Message
from typing import Final

_PROMPT_LIMIT: Final[int] = 5

class SessionService:
    def __init__(self):
        self._sessions: dict[str, SessionState] = {}

    def create_session(self, puzzle_id: str, mode: Difficulty) -> SessionState:
        session = SessionState(
            session_id=str(uuid.uuid4()),
            puzzle_id=puzzle_id,
            mode = mode,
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


    def mark_solved(self, session_id: str, final_score: int | None = None) -> SessionState:
        session = self.get_session(session_id)
        session.status = "solved"
        session.final_score = final_score
        self._sessions[session_id] = session
        return session

    def mark_gave_up(self, session_id: str, final_score: int | None = None) -> SessionState:
        session = self.get_session(session_id)
        session.status = "gave_up"
        session.final_score = final_score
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

    def has_remaining_prompts(self, session_id: str, max_prompts: int = _PROMPT_LIMIT) -> bool:
        session = self.get_session(session_id)
        return session.prompt_count < max_prompts