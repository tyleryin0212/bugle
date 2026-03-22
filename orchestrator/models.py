from typing import List
from pydantic import BaseModel
from session.models import SessionState


class OrchestratorResponse(BaseModel):
    reply: str
    session: SessionState
    was_moderated: bool = False
    newly_revealed_hints: List[int] = []
