"""
Medal definitions and evaluation.

Each medal is a dict with:
  id          — unique key (used in localStorage)
  name        — display name
  icon        — emoji shown on screen
  description — short tooltip / explanation
  check       — function(session) → bool
"""

from session.session_service import GameSession


def _hints_used(session: GameSession) -> int:
    return session.trail.count("hint")


MEDAL_DEFS = [
    {
        "id": "sniper",
        "name": "Sniper",
        "icon": "\U0001f3af",           # 🎯
        "description": "Solved on the first try",
        "check": lambda s: s.solved and s.attempts == 1,
    },
    {
        "id": "no_hints",
        "name": "No Hints",
        "icon": "\U0001f9e0",           # 🧠
        "description": "Solved without using any hints",
        "check": lambda s: s.solved and _hints_used(s) == 0,
    },
    {
        "id": "slow_and_steady",
        "name": "Slow & Steady",
        "icon": "\U0001f422",           # 🐢
        "description": "Used all available hints then solved it",
        "check": lambda s: s.solved and _hints_used(s) >= s.max_attempts - 1,
    },
    {
        "id": "speedrun",
        "name": "Speedrun",
        "icon": "\u26a1",               # ⚡
        "description": "Solved in under 25% of the time limit",
        "check": lambda s: (
            s.solved
            and s.start_time is not None
            and (s.time_limit - s.time_remaining) < s.time_limit * 0.25
        ),
    },
    {
        "id": "clean_run",
        "name": "Clean Run",
        "icon": "\u2728",               # ✨
        "description": "Solved with no off-track answers",
        "check": lambda s: s.solved and "bad" not in s.trail,
    },
    {
        "id": "clutch",
        "name": "Clutch",
        "icon": "\U0001f525",           # 🔥
        "description": "Solved on the very last attempt",
        "check": lambda s: s.solved and s.attempts == s.max_attempts,
    },
    {
        "id": "persistent",
        "name": "Persistent",
        "icon": "\U0001f4aa",           # 💪
        "description": "Used every single attempt (win or lose)",
        "check": lambda s: s.attempts == s.max_attempts,
    },
]


def evaluate_medals(session: GameSession) -> list[dict]:
    """Return list of medal dicts (without the check fn) earned this session."""
    earned = []
    for medal in MEDAL_DEFS:
        if medal["check"](session):
            earned.append({
                "id": medal["id"],
                "name": medal["name"],
                "icon": medal["icon"],
                "description": medal["description"],
            })
    return earned
