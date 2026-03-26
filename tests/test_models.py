from models.question import Question, QuestionView
from models.turn_result import TurnResult


# ── Question ────────────────────────────────────────────────────


class TestQuestion:
    def test_full_body_with_snippet(self, easy_question):
        assert easy_question.code_snippet in easy_question.full_body
        assert easy_question.body in easy_question.full_body

    def test_full_body_without_snippet(self):
        q = Question(
            id="q1", difficulty="easy", type="code", language="python",
            title="T", body="Just a body", answer_key="ans", hints=["h"],
        )
        assert q.full_body == "Just a body"

    def test_to_public_strips_secrets(self, easy_question):
        view = easy_question.to_public()
        assert isinstance(view, QuestionView)
        assert view.id == easy_question.id
        assert view.title == easy_question.title
        assert view.body == easy_question.body
        assert view.code_snippet == easy_question.code_snippet
        # Secrets should not exist on the view
        assert not hasattr(view, "answer_key")
        assert not hasattr(view, "hints")
        assert not hasattr(view, "accepted_answers")

    def test_to_public_tags_are_a_copy(self, easy_question):
        view = easy_question.to_public()
        view.tags.append("extra")
        assert "extra" not in easy_question.tags


# ── QuestionView ────────────────────────────────────────────────


class TestQuestionView:
    def test_full_body_with_snippet(self):
        view = QuestionView(
            id="v1", difficulty="easy", type="code", language="python",
            title="T", body="Body text", code_snippet="print('hi')",
        )
        assert "Body text" in view.full_body
        assert "print('hi')" in view.full_body

    def test_full_body_without_snippet(self):
        view = QuestionView(
            id="v1", difficulty="easy", type="code", language="python",
            title="T", body="Body text",
        )
        assert view.full_body == "Body text"


# ── TurnResult ──────────────────────────────────────────────────


class TestTurnResult:
    def test_defaults(self):
        r = TurnResult(
            type="feedback", message="msg",
            attempts_remaining=3, is_over=False, solved=False,
        )
        assert r.hint_text is None
        assert r.summary_feedback is None
        assert r.trail_string is None
        assert r.trail == []
        assert r.unlocked_pathway == []
        assert r.medals == []

    def test_full_construction(self):
        r = TurnResult(
            type="summary", message="Great job!",
            attempts_remaining=0, is_over=True, solved=True,
            trail=["bad", "good", "solved"],
            hint_text="hint1",
            summary_feedback="Well done",
            trail_string="BUGLE\n🟦🟧🟩",
            unlocked_pathway=[0, 1],
            medals=[{"id": "sniper", "name": "Sniper", "icon": "🎯", "description": "First try"}],
        )
        assert r.solved is True
        assert len(r.trail) == 3
        assert r.trail_string.startswith("BUGLE")
        assert len(r.medals) == 1
        assert r.medals[0]["id"] == "sniper"
