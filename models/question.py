from dataclasses import dataclass


@dataclass
class Question:
    body: str
    answer_key: str
    hints: list[str]
    difficulty: str  # "easy" or "hard"
