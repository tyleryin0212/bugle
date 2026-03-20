from .models import Puzzle


class PuzzleService:

    def __init__(self):
        self._puzzles = self._load_mock_puzzles()

    def get_today_puzzle(self) -> Puzzle:
        # MVP: just return the first one
        return self._puzzles[0]

    # for future usage, session recovery, etc.
    def get_puzzle_by_id(self, puzzle_id: str) -> Puzzle:
        for p in self._puzzles:
            if p.id == puzzle_id:
                return p
        raise ValueError("Puzzle not found")

    def _load_mock_puzzles(self):
        return [
            Puzzle(
                id="p1",
                title="N+1 Query Problem",
                description="Checkout latency increased significantly after a release.",
                code_snippet="""
for user in users:
    orders = db.query("SELECT * FROM orders WHERE user_id = ?", user.id)
""",
                canonical_answer="This is an N+1 query problem caused by repeated database calls inside a loop.",
                accepted_answers=[
                    "n+1 query",
                    "too many queries in loop",
                    "database call inside loop"
                ],
                hints=[
                    "Focus on how many database queries are executed.",
                    "Look at what happens inside the loop.",
                    "This is a classic ORM performance issue."
                ],
                difficulty="easy",
                language="python",
                tags=["database", "performance"]
            )
        ]