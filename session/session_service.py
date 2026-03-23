import time
import uuid

from models.question import Question

EASY_MAX_ATTEMPTS = 5
HARD_MAX_ATTEMPTS = 10

EASY_TIME_LIMIT = 300  # 5 minutes
HARD_TIME_LIMIT = 1200  # 20 minutes


class GameSession:
    def __init__(self, question: Question):
        self.session_id: str = str(uuid.uuid4())
        self.question = question
        self.max_attempts = (
            EASY_MAX_ATTEMPTS if question.difficulty == "easy" else HARD_MAX_ATTEMPTS
        )
        self.time_limit = (
            EASY_TIME_LIMIT if question.difficulty == "easy" else HARD_TIME_LIMIT
        )
        self.attempts = 0
        self.unlocked_pathway: list[int] = []
        self.solved = False
        self.start_time: float | None = None  # set when game starts
        self.trail: list[str] = []  # ordered turn outcomes: "good", "bad", "hint", "solved"

    def start_timer(self):
        """Call when the player sees the question and the game begins."""
        self.start_time = time.time()

    @property
    def time_remaining(self) -> float:
        if self.start_time is None:
            return float(self.time_limit)
        elapsed = time.time() - self.start_time
        return max(0.0, self.time_limit - elapsed)

    @property
    def timed_out(self) -> bool:
        return self.start_time is not None and self.time_remaining <= 0

    @property
    def is_over(self) -> bool:
        return self.solved or self.attempts >= self.max_attempts or self.timed_out

    def generate_trail_string(self) -> str:
        """Generate a Wordle-style shareable trail of colored squares."""
        symbols = {
            "good": "\U0001f7e7",    # 🟧 orange — close but not correct
            "bad": "\U0001f7e6",     # 🟦 blue — off track
            "hint": "\U0001f7e8",    # 🟨 yellow — used a hint
            "solved": "\U0001f7e9",  # 🟩 green — solved
        }
        squares = "".join(symbols.get(t, "⬜") for t in self.trail)
        title = self.question.title
        score = f"{self.attempts}/{self.max_attempts}"
        return f"BUGLE — {title}\n{squares} ({score})"

    def to_dict(self) -> dict:
        """Serialize session state for persistence (e.g., database, cache)."""
        return {
            "session_id": self.session_id,
            "question_id": self.question.id,
            "max_attempts": self.max_attempts,
            "time_limit": self.time_limit,
            "attempts": self.attempts,
            "unlocked_pathway": self.unlocked_pathway,
            "solved": self.solved,
            "start_time": self.start_time,
            "trail": self.trail,
        }

    @classmethod
    def from_dict(cls, data: dict, question: Question) -> "GameSession":
        """Restore a session from a serialized dict and a Question lookup."""
        if question.id != data["question_id"]:
            raise ValueError(
                f"Question ID mismatch: expected {data['question_id']}, got {question.id}"
            )
        session = cls(question)
        session.session_id = data["session_id"]
        session.attempts = data["attempts"]
        session.unlocked_pathway = data["unlocked_pathway"]
        session.solved = data["solved"]
        session.start_time = data["start_time"]
        session.trail = data["trail"]
        return session
