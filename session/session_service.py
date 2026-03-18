from models.question import Question

EASY_MAX_ATTEMPTS = 5
HARD_MAX_ATTEMPTS = 10


class GameSession:
    def __init__(self, question: Question):
        self.question = question
        self.max_attempts = (
            EASY_MAX_ATTEMPTS if question.difficulty == "easy" else HARD_MAX_ATTEMPTS
        )
        self.attempts = 0
        self.unlocked_pathway: list[int] = []
        self.solved = False

    @property
    def is_over(self) -> bool:
        return self.solved or self.attempts >= self.max_attempts
