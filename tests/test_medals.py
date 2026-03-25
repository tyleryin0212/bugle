import time

from session.session_service import GameSession
from skills.medals import evaluate_medals, _hints_used


# ── Helper ──────────────────────────────────────────────────────


def _session(question, *, solved=False, attempts=0, trail=None, elapsed=0):
    """Build a GameSession with preset state for medal testing."""
    s = GameSession(question)
    s.start_timer()
    s.start_time = time.time() - elapsed  # fake elapsed seconds
    s.solved = solved
    s.attempts = attempts
    s.trail = trail or []
    return s


def _medal_ids(session):
    """Return the set of medal IDs earned."""
    return {m["id"] for m in evaluate_medals(session)}


# ── Individual medal checks ─────────────────────────────────────


class TestSniper:
    def test_solved_first_try(self, easy_question):
        s = _session(easy_question, solved=True, attempts=1, trail=["solved"])
        assert "sniper" in _medal_ids(s)

    def test_not_awarded_on_second_attempt(self, easy_question):
        s = _session(easy_question, solved=True, attempts=2, trail=["bad", "solved"])
        assert "sniper" not in _medal_ids(s)

    def test_not_awarded_if_unsolved(self, easy_question):
        s = _session(easy_question, solved=False, attempts=1, trail=["bad"])
        assert "sniper" not in _medal_ids(s)


class TestNoHints:
    def test_solved_without_hints(self, easy_question):
        s = _session(easy_question, solved=True, attempts=2, trail=["bad", "solved"])
        assert "no_hints" in _medal_ids(s)

    def test_not_awarded_if_hints_used(self, easy_question):
        s = _session(easy_question, solved=True, attempts=3, trail=["hint", "bad", "solved"])
        assert "no_hints" not in _medal_ids(s)

    def test_not_awarded_if_unsolved(self, easy_question):
        s = _session(easy_question, solved=False, attempts=2, trail=["bad", "bad"])
        assert "no_hints" not in _medal_ids(s)


class TestSlowAndSteady:
    def test_all_hints_then_solved(self, easy_question):
        # easy has max_attempts=5, so max_hints = 4
        s = _session(
            easy_question, solved=True, attempts=5,
            trail=["hint", "hint", "hint", "hint", "solved"],
        )
        assert "slow_and_steady" in _medal_ids(s)

    def test_not_enough_hints(self, easy_question):
        s = _session(
            easy_question, solved=True, attempts=4,
            trail=["hint", "hint", "bad", "solved"],
        )
        assert "slow_and_steady" not in _medal_ids(s)

    def test_not_awarded_if_unsolved(self, easy_question):
        s = _session(
            easy_question, solved=False, attempts=5,
            trail=["hint", "hint", "hint", "hint", "bad"],
        )
        assert "slow_and_steady" not in _medal_ids(s)


class TestSpeedrun:
    def test_solved_quickly(self, easy_question):
        # easy time_limit = 300s, 25% = 75s, elapsed < 75s
        s = _session(easy_question, solved=True, attempts=1, trail=["solved"], elapsed=30)
        assert "speedrun" in _medal_ids(s)

    def test_not_awarded_if_slow(self, easy_question):
        s = _session(easy_question, solved=True, attempts=1, trail=["solved"], elapsed=200)
        assert "speedrun" not in _medal_ids(s)

    def test_not_awarded_if_unsolved(self, easy_question):
        s = _session(easy_question, solved=False, attempts=1, trail=["bad"], elapsed=10)
        assert "speedrun" not in _medal_ids(s)

    def test_not_awarded_without_timer(self, easy_question):
        s = GameSession(easy_question)
        s.solved = True
        s.attempts = 1
        s.trail = ["solved"]
        # start_time is None
        assert "speedrun" not in _medal_ids(s)


class TestCleanRun:
    def test_no_bad_answers(self, easy_question):
        s = _session(
            easy_question, solved=True, attempts=3,
            trail=["hint", "good", "solved"],
        )
        assert "clean_run" in _medal_ids(s)

    def test_not_awarded_with_bad_answer(self, easy_question):
        s = _session(
            easy_question, solved=True, attempts=3,
            trail=["bad", "good", "solved"],
        )
        assert "clean_run" not in _medal_ids(s)


class TestClutch:
    def test_solved_on_last_attempt(self, easy_question):
        s = _session(
            easy_question, solved=True, attempts=5,
            trail=["bad", "bad", "bad", "bad", "solved"],
        )
        assert "clutch" in _medal_ids(s)

    def test_not_awarded_if_attempts_left(self, easy_question):
        s = _session(
            easy_question, solved=True, attempts=3,
            trail=["bad", "bad", "solved"],
        )
        assert "clutch" not in _medal_ids(s)


class TestPersistent:
    def test_all_attempts_used_solved(self, easy_question):
        s = _session(
            easy_question, solved=True, attempts=5,
            trail=["bad", "bad", "bad", "bad", "solved"],
        )
        assert "persistent" in _medal_ids(s)

    def test_all_attempts_used_unsolved(self, easy_question):
        s = _session(
            easy_question, solved=False, attempts=5,
            trail=["bad", "bad", "bad", "bad", "bad"],
        )
        assert "persistent" in _medal_ids(s)

    def test_not_awarded_if_attempts_left(self, easy_question):
        s = _session(easy_question, solved=True, attempts=2, trail=["bad", "solved"])
        assert "persistent" not in _medal_ids(s)


# ── Combinations and edge cases ─────────────────────────────────


class TestMedalCombinations:
    def test_sniper_earns_multiple(self, easy_question):
        """A first-try solve should earn sniper + no_hints + speedrun + clean_run."""
        s = _session(easy_question, solved=True, attempts=1, trail=["solved"], elapsed=5)
        ids = _medal_ids(s)
        assert "sniper" in ids
        assert "no_hints" in ids
        assert "speedrun" in ids
        assert "clean_run" in ids

    def test_no_medals_on_quick_loss(self, easy_question):
        """Losing on first attempt earns nothing."""
        s = _session(easy_question, solved=False, attempts=1, trail=["bad"])
        ids = _medal_ids(s)
        assert ids == set()

    def test_empty_trail(self, easy_question):
        """Edge case: empty trail, no attempts."""
        s = _session(easy_question, solved=False, attempts=0, trail=[])
        ids = _medal_ids(s)
        assert ids == set()

    def test_hard_question_scales(self, hard_question):
        """Hard question has 10 attempts — medals scale accordingly."""
        s = _session(
            hard_question, solved=True, attempts=10,
            trail=["hint"] * 9 + ["solved"],
        )
        ids = _medal_ids(s)
        assert "slow_and_steady" in ids
        assert "clutch" in ids
        assert "persistent" in ids
        assert "sniper" not in ids


class TestHintsUsedHelper:
    def test_counts_hints_in_trail(self, easy_question):
        s = _session(easy_question, trail=["hint", "bad", "hint", "good"])
        assert _hints_used(s) == 2

    def test_no_hints(self, easy_question):
        s = _session(easy_question, trail=["bad", "good", "solved"])
        assert _hints_used(s) == 0

    def test_empty_trail(self, easy_question):
        s = _session(easy_question, trail=[])
        assert _hints_used(s) == 0


class TestEvaluateMedalsReturnFormat:
    def test_returned_dicts_have_correct_keys(self, easy_question):
        s = _session(easy_question, solved=True, attempts=1, trail=["solved"], elapsed=5)
        medals = evaluate_medals(s)
        assert len(medals) > 0
        for m in medals:
            assert "id" in m
            assert "name" in m
            assert "icon" in m
            assert "description" in m
            assert "check" not in m  # should NOT leak the lambda
