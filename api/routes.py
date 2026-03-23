import os

from flask import Blueprint, request, jsonify, send_from_directory

from models.question import Question
from session.session_service import GameSession
from orchestrator.router import process_turn
from puzzle.puzzle_service import load_questions, get_daily_pair

api = Blueprint("api", __name__, url_prefix="/api")

_ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "assets")


@api.route("/assets/<path:filename>")
def serve_asset(filename):
    return send_from_directory(_ASSETS_DIR, filename)

# ── In-memory stores (swap for DB/Redis later) ─────────────────
_sessions: dict[str, dict] = {}        # session_id → serialized session
_questions: dict[str, Question] = {}   # question_id → Question (needed to restore sessions)


def _cache_question(q: Question):
    """Keep a reference so we can restore sessions without re-reading JSON."""
    _questions[q.id] = q


def _get_session(session_id: str) -> GameSession | None:
    data = _sessions.get(session_id)
    if data is None:
        return None
    question = _questions.get(data["question_id"])
    if question is None:
        return None
    return GameSession.from_dict(data, question)


def _save_session(session: GameSession):
    _sessions[session.session_id] = session.to_dict()


# ── Questions ───────────────────────────────────────────────────


@api.route("/questions")
def list_questions():
    difficulty = request.args.get("difficulty")
    if difficulty not in ("easy", "hard"):
        return jsonify(error="difficulty must be 'easy' or 'hard'"), 400

    questions = load_questions(difficulty)
    for q in questions:
        _cache_question(q)

    return jsonify([vars(q.to_public()) for q in questions])


@api.route("/daily")
def daily_pair():
    easy, hard = get_daily_pair()
    _cache_question(easy)
    _cache_question(hard)
    return jsonify(easy=vars(easy.to_public()), hard=vars(hard.to_public()))


# ── Sessions ────────────────────────────────────────────────────


@api.route("/sessions", methods=["POST"])
def create_session():
    body = request.get_json(silent=True) or {}
    question_id = body.get("question_id")
    if not question_id:
        return jsonify(error="question_id is required"), 400

    question = _questions.get(question_id)
    if question is None:
        # Try loading from both pools
        for diff in ("easy", "hard"):
            for q in load_questions(diff):
                _cache_question(q)
        question = _questions.get(question_id)

    if question is None:
        return jsonify(error=f"question '{question_id}' not found"), 404

    session = GameSession(question)
    session.start_timer()
    _save_session(session)

    return jsonify(
        session_id=session.session_id,
        question=vars(question.to_public()),
        max_attempts=session.max_attempts,
        time_limit=session.time_limit,
    ), 201


@api.route("/sessions/<session_id>")
def get_session(session_id):
    session = _get_session(session_id)
    if session is None:
        return jsonify(error="session not found"), 404

    return jsonify(
        session_id=session.session_id,
        attempts=session.attempts,
        max_attempts=session.max_attempts,
        time_remaining=session.time_remaining,
        is_over=session.is_over,
        solved=session.solved,
        trail=session.trail,
        unlocked_pathway=session.unlocked_pathway,
    )


@api.route("/sessions/<session_id>/turn", methods=["POST"])
def submit_turn(session_id):
    session = _get_session(session_id)
    if session is None:
        return jsonify(error="session not found"), 404

    body = request.get_json(silent=True) or {}
    user_input = body.get("input", "")

    result = process_turn(session, user_input)
    _save_session(session)

    response = {
        "type": result.type,
        "message": result.message,
        "attempts_remaining": result.attempts_remaining,
        "is_over": result.is_over,
        "solved": result.solved,
        "trail": result.trail,
        "unlocked_pathway": result.unlocked_pathway,
    }
    if result.hint_text:
        response["hint_text"] = result.hint_text
    if result.summary_feedback:
        response["summary_feedback"] = result.summary_feedback
    if result.trail_string:
        response["trail_string"] = result.trail_string

    # Reveal answer key and medals when game is over
    question = _questions.get(session.question.id)
    if result.is_over and question:
        response["answer_key"] = question.answer_key
    if result.medals:
        response["medals"] = result.medals

    return jsonify(response)
