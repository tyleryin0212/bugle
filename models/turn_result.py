from dataclasses import dataclass, field


@dataclass
class TurnResult:
    """Structured response from the router — presentation-agnostic."""

    type: str  # "hint", "feedback", "cheating", "summary"
    message: str  # primary text (rationale, cheating warning, summary feedback)
    attempts_remaining: int
    is_over: bool
    solved: bool
    trail: list[str] = field(default_factory=list)
    hint_text: str | None = None
    summary_feedback: str | None = None
    trail_string: str | None = None
    unlocked_pathway: list[int] = field(default_factory=list)
    medals: list[dict] = field(default_factory=list)
