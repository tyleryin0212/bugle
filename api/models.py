from pydantic import BaseModel, Field
from puzzle.models import Difficulty


class StartSessionRequest(BaseModel):
    mode: Difficulty


class SendMessageRequest(BaseModel):
    message: str = Field(max_length=500)


class FeedbackRequest(BaseModel):
    message: str = Field(max_length=2000)
