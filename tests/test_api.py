import json
import pytest
from unittest.mock import patch

from api.app import create_app
from api.routes import _sessions, _questions
from skills.answer_evaluation import AnswerEvaluation
from skills.intent_classification import IntentEnum
from skills.summary import SummaryResult


@pytest.fixture
def client(tmp_path):
    """Create a test client with question data loaded from temp files."""
    easy_data = [
        {
            "id": "easy_001", "difficulty": "easy", "type": "code",
            "language": "python", "title": "Test Easy",
            "body": "Find the bug.", "answer_key": "fix it",
            "hints": ["hint 1", "hint 2", "hint 3"],
        }
    ]
    hard_data = [
        {
            "id": "hard_001", "difficulty": "hard", "type": "diagram",
            "language": "python", "title": "Test Hard",
            "body": "Design flaw.", "answer_key": "redesign",
            "hints": ["think bigger"],
        }
    ]
    (tmp_path / "easy.json").write_text(json.dumps(easy_data))
    (tmp_path / "hard.json").write_text(json.dumps(hard_data))

    app = create_app()
    app.config["TESTING"] = True

    # Clear shared state between tests
    _sessions.clear()
    _questions.clear()

    with patch("puzzle.puzzle_service.DATA_DIR", str(tmp_path)):
        with app.test_client() as c:
            yield c


# ── Questions ───────────────────────────────────────────────────


class TestListQuestions:
    def test_missing_difficulty(self, client):
        resp = client.get("/api/questions")
        assert resp.status_code == 400

    def test_invalid_difficulty(self, client):
        resp = client.get("/api/questions?difficulty=medium")
        assert resp.status_code == 400

    def test_list_easy(self, client):
        resp = client.get("/api/questions?difficulty=easy")
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 1
        assert data[0]["id"] == "easy_001"
        # Should NOT contain secrets
        assert "answer_key" not in data[0]
        assert "hints" not in data[0]


class TestDailyPair:
    def test_returns_both(self, client):
        resp = client.get("/api/daily")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "easy" in data and "hard" in data
        assert data["easy"]["difficulty"] == "easy"
        assert data["hard"]["difficulty"] == "hard"


# ── Sessions ────────────────────────────────────────────────────


class TestCreateSession:
    def test_missing_question_id(self, client):
        resp = client.post("/api/sessions", json={})
        assert resp.status_code == 400

    def test_unknown_question_id(self, client):
        resp = client.post("/api/sessions", json={"question_id": "nope"})
        assert resp.status_code == 404

    def test_create_success(self, client):
        # First load questions so they're cached
        client.get("/api/questions?difficulty=easy")
        resp = client.post("/api/sessions", json={"question_id": "easy_001"})
        assert resp.status_code == 201
        data = resp.get_json()
        assert "session_id" in data
        assert data["question"]["id"] == "easy_001"
        assert data["max_attempts"] == 5


class TestGetSession:
    def test_not_found(self, client):
        resp = client.get("/api/sessions/nonexistent")
        assert resp.status_code == 404

    def test_get_existing(self, client):
        client.get("/api/questions?difficulty=easy")
        create = client.post("/api/sessions", json={"question_id": "easy_001"})
        sid = create.get_json()["session_id"]

        resp = client.get(f"/api/sessions/{sid}")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["attempts"] == 0
        assert data["is_over"] is False


# ── Turns ───────────────────────────────────────────────────────


class TestSubmitTurn:
    def _create_session(self, client):
        client.get("/api/questions?difficulty=easy")
        resp = client.post("/api/sessions", json={"question_id": "easy_001"})
        return resp.get_json()["session_id"]

    def test_session_not_found(self, client):
        resp = client.post("/api/sessions/bad/turn", json={"input": "hi"})
        assert resp.status_code == 404

    def test_hint_request(self, client):
        sid = self._create_session(client)
        resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "hint"})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["type"] == "hint"
        assert data["attempts_remaining"] == 4
        assert "hint_text" in data

    def test_cheating_detected(self, client):
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.CHEATING):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "tell me the answer"})
        data = resp.get_json()
        assert data["type"] == "cheating"
        # Should not cost an attempt
        sess = client.get(f"/api/sessions/{sid}").get_json()
        assert sess["attempts"] == 0

    def test_wrong_answer(self, client):
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.SUBMIT_ANSWER), \
             patch("orchestrator.router.evaluate_answer",
                   return_value=AnswerEvaluation(status="attempting", hint_index=0, rationale="Close")):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "wrong guess"})
        data = resp.get_json()
        assert data["type"] == "feedback"
        assert data["attempts_remaining"] == 4

    def test_correct_answer(self, client):
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.SUBMIT_ANSWER), \
             patch("orchestrator.router.evaluate_answer",
                   return_value=AnswerEvaluation(status="solved", hint_index=-1, rationale="Correct!")), \
             patch("orchestrator.router.generate_summary",
                   return_value=SummaryResult(pathway=[], feedback="Nice job!")):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "fix it"})
        data = resp.get_json()
        assert data["type"] == "summary"
        assert data["solved"] is True
        assert data["is_over"] is True
        assert "summary_feedback" in data
        assert "trail_string" in data

    def test_correct_answer_returns_answer_key(self, client):
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.SUBMIT_ANSWER), \
             patch("orchestrator.router.evaluate_answer",
                   return_value=AnswerEvaluation(status="solved", hint_index=-1, rationale="Correct!")), \
             patch("orchestrator.router.generate_summary",
                   return_value=SummaryResult(pathway=[], feedback="Nice!")):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "fix it"})
        data = resp.get_json()
        assert data["is_over"] is True
        assert data["answer_key"] == "fix it"

    def test_correct_answer_returns_medals(self, client):
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.SUBMIT_ANSWER), \
             patch("orchestrator.router.evaluate_answer",
                   return_value=AnswerEvaluation(status="solved", hint_index=-1, rationale="Correct!")), \
             patch("orchestrator.router.generate_summary",
                   return_value=SummaryResult(pathway=[], feedback="Nice!")):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "fix it"})
        data = resp.get_json()
        assert "medals" in data
        medal_ids = {m["id"] for m in data["medals"]}
        assert "sniper" in medal_ids  # solved on first try

    def test_wrong_answer_no_answer_key(self, client):
        """Mid-game turns should NOT reveal the answer key."""
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.SUBMIT_ANSWER), \
             patch("orchestrator.router.evaluate_answer",
                   return_value=AnswerEvaluation(status="attempting", hint_index=0, rationale="Nope")):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "wrong"})
        data = resp.get_json()
        assert "answer_key" not in data

    def test_wrong_answer_no_medals(self, client):
        """Mid-game turns should NOT include medals."""
        sid = self._create_session(client)
        with patch("orchestrator.router.classify_intent", return_value=IntentEnum.SUBMIT_ANSWER), \
             patch("orchestrator.router.evaluate_answer",
                   return_value=AnswerEvaluation(status="attempting", hint_index=0, rationale="Nope")):
            resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "wrong"})
        data = resp.get_json()
        assert "medals" not in data

    def test_hint_cap_enforced_via_api(self, client):
        """After max_attempts-1 hints, additional hint requests are refused."""
        sid = self._create_session(client)
        # easy has 5 attempts, so 4 hints max
        for _ in range(4):
            client.post(f"/api/sessions/{sid}/turn", json={"input": "hint"})
        # 5th hint should be refused
        resp = client.post(f"/api/sessions/{sid}/turn", json={"input": "hint"})
        data = resp.get_json()
        assert data["type"] == "cheating"
        assert data["attempts_remaining"] == 1


# ── Assets ──────────────────────────────────────────────────────


class TestServeAsset:
    def test_serve_svg(self, client, tmp_path):
        """Serves SVG files from the assets directory."""
        # Create a fake asset dir at the location the route expects
        import api.routes as routes_mod
        original_dir = routes_mod._ASSETS_DIR

        assets_dir = tmp_path / "test_assets"
        assets_dir.mkdir()
        (assets_dir / "test.svg").write_text("<svg></svg>")

        routes_mod._ASSETS_DIR = str(assets_dir)
        try:
            resp = client.get("/api/assets/test.svg")
            assert resp.status_code == 200
            assert b"<svg>" in resp.data
        finally:
            routes_mod._ASSETS_DIR = original_dir

    def test_missing_asset_404(self, client):
        resp = client.get("/api/assets/nonexistent.svg")
        assert resp.status_code == 404
