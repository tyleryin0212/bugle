import json
import os
from datetime import date
from unittest.mock import patch, mock_open

from models.question import Question
from puzzle.puzzle_service import load_questions, get_daily_pair

SAMPLE_EASY = [
    {
        "id": "easy_001",
        "difficulty": "easy",
        "type": "code",
        "language": "python",
        "title": "Test Easy",
        "body": "Find the bug.",
        "answer_key": "fix it",
        "hints": ["hint 1"],
    },
    {
        "id": "easy_002",
        "difficulty": "easy",
        "type": "code",
        "language": "python",
        "title": "Test Easy 2",
        "body": "Another bug.",
        "answer_key": "fix that",
        "hints": ["hint A"],
    },
]

SAMPLE_HARD = [
    {
        "id": "hard_001",
        "difficulty": "hard",
        "type": "diagram",
        "language": "python",
        "title": "Test Hard",
        "body": "Design flaw.",
        "answer_key": "redesign it",
        "hints": ["think bigger"],
    },
]


class TestLoadQuestions:
    def test_loads_and_returns_question_objects(self, tmp_path):
        filepath = tmp_path / "easy.json"
        filepath.write_text(json.dumps(SAMPLE_EASY))
        with patch("puzzle.puzzle_service.DATA_DIR", str(tmp_path)):
            questions = load_questions("easy")
        assert len(questions) == 2
        assert all(isinstance(q, Question) for q in questions)
        assert questions[0].id == "easy_001"
        assert questions[1].title == "Test Easy 2"


class TestGetDailyPair:
    def test_returns_easy_and_hard(self, tmp_path):
        (tmp_path / "easy.json").write_text(json.dumps(SAMPLE_EASY))
        (tmp_path / "hard.json").write_text(json.dumps(SAMPLE_HARD))
        with patch("puzzle.puzzle_service.DATA_DIR", str(tmp_path)):
            easy, hard = get_daily_pair()
        assert easy.difficulty == "easy"
        assert hard.difficulty == "hard"

    def test_rotation_wraps_around(self, tmp_path):
        (tmp_path / "easy.json").write_text(json.dumps(SAMPLE_EASY))
        (tmp_path / "hard.json").write_text(json.dumps(SAMPLE_HARD))
        with patch("puzzle.puzzle_service.DATA_DIR", str(tmp_path)):
            # Two different dates should potentially give different easy questions
            # since the pool has 2 items
            with patch("puzzle.puzzle_service.date") as mock_date:
                mock_date.today.return_value = date(2025, 1, 1)
                mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
                e1, _ = get_daily_pair()
            with patch("puzzle.puzzle_service.date") as mock_date:
                mock_date.today.return_value = date(2025, 1, 2)
                mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
                e2, _ = get_daily_pair()
        # Day 0 and Day 1 should give index 0 and 1 respectively
        assert e1.id == "easy_001"
        assert e2.id == "easy_002"
