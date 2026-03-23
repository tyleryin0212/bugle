from dataclasses import dataclass, field


@dataclass
class QuestionView:
    """Public-facing question data safe to send to a frontend client."""

    id: str
    difficulty: str
    type: str
    language: str
    title: str
    body: str
    code_snippet: str | None = None
    diagram: str | None = None
    tags: list[str] = field(default_factory=list)

    @property
    def full_body(self) -> str:
        if self.code_snippet:
            return f"{self.body}\n\n{self.code_snippet}"
        return self.body


@dataclass
class Question:
    id: str
    difficulty: str  # "easy" or "hard"
    type: str  # "code", "diagram", "concept"
    language: str
    title: str
    body: str
    answer_key: str
    hints: list[str]
    code_snippet: str | None = None
    diagram: str | None = None
    accepted_answers: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    @property
    def full_body(self) -> str:
        """Body + code snippet combined, for sending to LLM skills."""
        if self.code_snippet:
            return f"{self.body}\n\n{self.code_snippet}"
        return self.body

    def to_public(self) -> QuestionView:
        """Return a view of this question without secret fields."""
        return QuestionView(
            id=self.id,
            difficulty=self.difficulty,
            type=self.type,
            language=self.language,
            title=self.title,
            body=self.body,
            code_snippet=self.code_snippet,
            diagram=self.diagram,
            tags=list(self.tags),
        )
