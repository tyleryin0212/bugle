import json
import os
from datetime import date

from models.question import Question

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# Anchor date for daily rotation — day 0 of the puzzle calendar
_EPOCH = date(2025, 1, 1)


def load_questions(difficulty: str) -> list[Question]:
    """Load all questions for a given difficulty from its JSON file."""
    filepath = os.path.join(DATA_DIR, f"{difficulty}.json")
    with open(filepath) as f:
        data = json.load(f)
    return [Question(**item) for item in data]


def get_daily_pair() -> tuple[Question, Question]:
    """Return today's (easy, hard) question pair.

    Easy and hard pools are indexed independently so mismatched
    pool sizes are never a problem — each cycles at its own rate.
    """
    easy_pool = load_questions("easy")
    hard_pool = load_questions("hard")

    day_index = (date.today() - _EPOCH).days
    easy_q = easy_pool[day_index % len(easy_pool)]
    hard_q = hard_pool[day_index % len(hard_pool)]

    return easy_q, hard_q
