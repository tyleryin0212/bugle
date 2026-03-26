from typing import List, Literal, Optional
from pydantic import BaseModel, Field


Difficulty = Literal["easy", "hard"]


class Concept(BaseModel):
    term: str
    definition: str


class Puzzle(BaseModel):
    id: str
    title: str
    description: str
    code_snippet: Optional[str] = None
    canonical_answer: str
    accepted_answers: List[str] = Field(default_factory=list)
    hints: List[str] = Field(default_factory=list)
    difficulty: Difficulty
    tags: List[str] = Field(default_factory=list)
    language: str
    summary: str = ""
    concepts: List[Concept] = Field(default_factory=list)