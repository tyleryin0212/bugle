import time
from unittest.mock import patch

from session.session_service import (
    GameSession,
    EASY_MAX_ATTEMPTS,
    HARD_MAX_ATTEMPTS,
    EASY_TIME_LIMIT,
    HARD_TIME_LIMIT,
)


# ── Init & difficulty config ────────────────────────────────────


class TestSessionInit:
    def test_easy_config(self, easy_question):
        s = GameSession(easy_question)
        assert s.max_attempts == EASY_MAX_ATTEMPTS
        assert s.time_limit == EASY_TIME_LIMIT
        assert s.attempts == 0
        assert s.solved is False
        assert s.trail == []
        assert s.unlocked_pathway == []
        assert s.start_time is None

    def test_hard_config(self, hard_question):
        s = GameSession(hard_question)
        assert s.max_attempts == HARD_MAX_ATTEMPTS
        assert s.time_limit == HARD_TIME_LIMIT

    def test_unique_session_ids(self, easy_question):
        s1 = GameSession(easy_question)
        s2 = GameSession(easy_question)
        assert s1.session_id != s2.session_id


# ── Timer ───────────────────────────────────────────────────────


class TestTimer:
    def test_time_remaining_before_start(self, easy_question):
        s = GameSession(easy_question)
        assert s.time_remaining == float(EASY_TIME_LIMIT)

    def test_start_timer(self, easy_question):
        s = GameSession(easy_question)
        s.start_timer()
        assert s.start_time is not None
        assert s.time_remaining <= EASY_TIME_LIMIT

    def test_timed_out_false_before_start(self, easy_question):
        s = GameSession(easy_question)
        assert s.timed_out is False

    def test_timed_out_true_after_expiry(self, easy_question):
        s = GameSession(easy_question)
        # Pretend the timer started 10 minutes ago (easy limit is 5 min)
        s.start_time = time.time() - 600
        assert s.timed_out is True
        assert s.time_remaining == 0.0


# ── is_over ─────────────────────────────────────────────────────


class TestIsOver:
    def test_not_over_initially(self, easy_question):
        s = GameSession(easy_question)
        assert s.is_over is False

    def test_over_when_solved(self, easy_question):
        s = GameSession(easy_question)
        s.solved = True
        assert s.is_over is True

    def test_over_when_max_attempts(self, easy_question):
        s = GameSession(easy_question)
        s.attempts = s.max_attempts
        assert s.is_over is True

    def test_over_when_timed_out(self, easy_question):
        s = GameSession(easy_question)
        s.start_time = time.time() - 600
        assert s.is_over is True


# ── Trail string ────────────────────────────────────────────────


class TestTrailString:
    def test_empty_trail(self, easy_question):
        s = GameSession(easy_question)
        result = s.generate_trail_string()
        assert "BUGLE" in result
        assert "(0/5)" in result

    def test_mixed_trail(self, easy_question):
        s = GameSession(easy_question)
        s.trail = ["bad", "good", "hint", "solved"]
        s.attempts = 4
        result = s.generate_trail_string()
        assert "\U0001f7e6" in result  # blue
        assert "\U0001f7e7" in result  # orange
        assert "\U0001f7e8" in result  # yellow
        assert "\U0001f7e9" in result  # green
        assert "(4/5)" in result

    def test_unknown_outcome_gets_white_square(self, easy_question):
        s = GameSession(easy_question)
        s.trail = ["unknown"]
        s.attempts = 1
        result = s.generate_trail_string()
        assert "\u2b1c" in result  # ⬜


# ── Serialization ───────────────────────────────────────────────


class TestSerialization:
    def test_round_trip(self, easy_question):
        s = GameSession(easy_question)
        s.start_timer()
        s.attempts = 2
        s.trail = ["bad", "good"]
        s.unlocked_pathway = [0, 2]
        s.solved = False

        data = s.to_dict()
        restored = GameSession.from_dict(data, easy_question)

        assert restored.session_id == s.session_id
        assert restored.attempts == 2
        assert restored.trail == ["bad", "good"]
        assert restored.unlocked_pathway == [0, 2]
        assert restored.solved is False
        assert restored.start_time == s.start_time

    def test_to_dict_keys(self, easy_question):
        s = GameSession(easy_question)
        data = s.to_dict()
        expected_keys = {
            "session_id", "question_id", "max_attempts", "time_limit",
            "attempts", "unlocked_pathway", "solved", "start_time", "trail",
        }
        assert set(data.keys()) == expected_keys

    def test_from_dict_question_mismatch(self, easy_question, hard_question):
        s = GameSession(easy_question)
        data = s.to_dict()
        import pytest
        with pytest.raises(ValueError, match="mismatch"):
            GameSession.from_dict(data, hard_question)
