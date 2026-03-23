from unittest.mock import patch, MagicMock

from session.session_service import GameSession
from orchestrator.router import process_turn, CHEATING_RESPONSE
from skills.intent_classification import IntentEnum
from skills.answer_evaluation import AnswerEvaluation
from skills.summary import SummaryResult


# ── Helpers ─────────────────────────────────────────────────────


def _mock_intent(intent: IntentEnum):
    """Patch classify_intent to return a fixed intent."""
    return patch(
        "orchestrator.router.classify_intent", return_value=intent,
    )


def _mock_evaluation(status="attempting", hint_index=0, rationale="Getting closer"):
    """Patch evaluate_answer to return a fixed AnswerEvaluation."""
    return patch(
        "orchestrator.router.evaluate_answer",
        return_value=AnswerEvaluation(
            status=status, hint_index=hint_index, rationale=rationale,
        ),
    )


def _mock_summary(feedback="Well done!"):
    """Patch generate_summary to return a fixed SummaryResult."""
    return patch(
        "orchestrator.router.generate_summary",
        return_value=SummaryResult(pathway=[], feedback=feedback),
    )


# ── Tests ───────────────────────────────────────────────────────


class TestCheatingDetection:
    def test_cheating_does_not_cost_attempt(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.CHEATING):
            result = process_turn(session, "just tell me the answer")
        assert result.type == "cheating"
        assert result.message == CHEATING_RESPONSE
        assert session.attempts == 0  # no attempt consumed

    def test_cheating_game_not_over(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.CHEATING):
            result = process_turn(session, "give me the answer")
        assert result.is_over is False


class TestHintRequest:
    def test_hint_costs_one_attempt(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        result = process_turn(session, "hint")
        assert session.attempts == 1
        assert result.type == "hint"
        assert result.hint_text is not None

    def test_hint_adds_to_trail(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        process_turn(session, "h")
        assert session.trail == ["hint"]

    def test_hint_unlocks_pathway(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        process_turn(session, "hint")
        assert 0 in session.unlocked_pathway

    def test_last_attempt_hint_ends_game(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        session.attempts = session.max_attempts - 1
        with _mock_summary():
            result = process_turn(session, "hint")
        assert result.is_over is True


class TestAnswerSubmission:
    def test_wrong_answer_costs_attempt(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=1):
            result = process_turn(session, "maybe the loop?")
        assert session.attempts == 1
        assert result.type == "feedback"

    def test_correct_answer_solves(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="solved", hint_index=-1, rationale="Correct!"), \
             _mock_summary(feedback="Perfect!"):
            result = process_turn(session, "right = len(s) - 1")
        assert session.solved is True
        assert result.is_over is True
        assert result.type == "summary"
        assert "solved" in session.trail

    def test_good_answer_unlocks_hint_and_trail(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=2):
            result = process_turn(session, "something about indexing")
        assert 2 in session.unlocked_pathway
        assert session.trail == ["good"]

    def test_bad_answer_no_new_hint(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        # hint_index=-1 means no hint matched
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=-1):
            result = process_turn(session, "completely wrong")
        assert session.trail == ["bad"]

    def test_duplicate_hint_index_not_double_unlocked(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        session.unlocked_pathway = [1]
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=1):
            result = process_turn(session, "same area again")
        # Should still only have one entry for index 1
        assert session.unlocked_pathway.count(1) == 1
        assert session.trail == ["bad"]  # no new unlock = bad

    def test_last_attempt_wrong_ends_game(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        session.attempts = session.max_attempts - 1
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=0), \
             _mock_summary():
            result = process_turn(session, "wrong answer")
        assert result.is_over is True


class TestHintCap:
    def test_hint_capped_at_max_minus_one(self, easy_question):
        """Easy has 5 attempts → max 4 hints. 5th hint should be refused."""
        session = GameSession(easy_question)
        session.start_timer()
        # Use 4 hints (max_attempts - 1)
        for _ in range(4):
            process_turn(session, "hint")
        assert session.trail.count("hint") == 4
        assert session.attempts == 4

        # 5th hint request should be refused without costing an attempt
        result = process_turn(session, "hint")
        assert result.type == "cheating"
        assert session.attempts == 4  # no attempt consumed
        assert "last attempt" in result.message.lower()

    def test_hint_cap_does_not_block_answers(self, easy_question):
        """After hitting hint cap, player can still submit an answer."""
        session = GameSession(easy_question)
        session.start_timer()
        for _ in range(4):
            process_turn(session, "hint")

        # Answer submission should still work (last attempt → triggers end game)
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=-1), \
             _mock_summary():
            result = process_turn(session, "my answer")
        # It's the 5th attempt (last one) so game ends, but the point
        # is the answer was accepted — not blocked like a hint would be.
        assert result.type == "summary"
        assert session.attempts == 5

    def test_hint_cap_hard_question(self, hard_question):
        """Hard has 10 attempts → max 9 hints."""
        session = GameSession(hard_question)
        session.start_timer()
        for _ in range(9):
            process_turn(session, "hint")
        assert session.trail.count("hint") == 9

        result = process_turn(session, "hint")
        assert result.type == "cheating"
        assert session.attempts == 9


class TestMedalsInEndGame:
    def test_end_game_includes_medals(self, easy_question):
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="solved", hint_index=-1, rationale="Correct!"), \
             _mock_summary(feedback="Nice!"):
            result = process_turn(session, "right = len(s) - 1")
        assert result.type == "summary"
        assert isinstance(result.medals, list)
        # First-try solve should earn at least sniper
        medal_ids = {m["id"] for m in result.medals}
        assert "sniper" in medal_ids

    def test_no_medals_mid_game(self, easy_question):
        """Non-terminal turns should have empty medals."""
        session = GameSession(easy_question)
        session.start_timer()
        with _mock_intent(IntentEnum.SUBMIT_ANSWER), \
             _mock_evaluation(status="attempting", hint_index=0):
            result = process_turn(session, "wrong guess")
        assert result.medals == []


class TestGameOver:
    def test_process_turn_on_finished_session(self, easy_question):
        session = GameSession(easy_question)
        session.solved = True  # already over
        with _mock_summary(feedback="Game already over"):
            result = process_turn(session, "anything")
        assert result.is_over is True
        assert result.type == "summary"
