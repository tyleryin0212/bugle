from datetime import datetime, timezone
from typing import Literal, List
from pydantic import BaseModel, Field
from puzzle.models import Difficulty

SessionStatus = Literal["active", "solved", "gave_up", "expired"]
Role = Literal["user", "assistant"]

class Message(BaseModel):
    role: Role
    content: str

class SessionState(BaseModel):
    session_id: str
    puzzle_id: str
    prompt_count: int = 0
    hint_count: int = 0
    status: SessionStatus = "active"
    messages: List[Message] = Field(default_factory=list)
    mode: Difficulty
    revealed_hints: List[int] = Field(default_factory=list)
    trail: List[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))