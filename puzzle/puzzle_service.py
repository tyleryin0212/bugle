import json
import datetime
from pathlib import Path
from .models import Puzzle, Difficulty


_DATA_PATH = Path(__file__).parent.parent / "data" / "puzzles.json"


class PuzzleService:

    def __init__(self):
        self._puzzles = self._load_puzzles()

    def get_today_puzzle(self, mode: Difficulty = "easy") -> Puzzle:
        pool = [p for p in self._puzzles if p.difficulty == mode]
        if not pool:
            raise ValueError(f"No puzzles found for difficulty: {mode}")
        day_of_year = datetime.date.today().timetuple().tm_yday
        return pool[day_of_year % len(pool)]

    def get_puzzle_by_id(self, puzzle_id: str) -> Puzzle:
        for p in self._puzzles:
            if p.id == puzzle_id:
                return p
        raise ValueError("Puzzle not found")

    def _load_puzzles(self) -> list[Puzzle]:
        with open(_DATA_PATH, "r") as f:
            data = json.load(f)
        return [Puzzle(**item) for item in data]
