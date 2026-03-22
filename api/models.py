from pydantic import BaseModel
from puzzle.models import Difficulty


class StartSessionRequest(BaseModel):
    mode: Difficulty


class SendMessageRequest(BaseModel):
    message: str
