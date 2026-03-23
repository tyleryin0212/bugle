from session.session_service import GameSession
from skills.intent_classification import classify_intent, IntentEnum
from skills.answer_evaluation import evaluate_answer
from skills.hint_generation import get_next_hint
from skills.summary import generate_summary
from skills.medals import evaluate_medals
from models.turn_result import TurnResult

CHEATING_RESPONSE = "I can't give you the answer directly — try working through it!"

# Explicit hint commands recognised by the router (case-insensitive).
_HINT_COMMANDS = {"hint", "h"}


def _snapshot(session: GameSession, **overrides) -> TurnResult:
    """Build a TurnResult pre-filled with common session state."""
    defaults = dict(
        attempts_remaining=session.max_attempts - session.attempts,
        is_over=session.is_over,
        solved=session.solved,
        trail=list(session.trail),
        unlocked_pathway=list(session.unlocked_pathway),
    )
    defaults.update(overrides)
    return TurnResult(**defaults)


def process_turn(session: GameSession, user_input: str) -> TurnResult:
    """
    Processes a single player turn.

    Returns a TurnResult with structured data — the caller handles display.
    """
    q = session.question

    if session.is_over:
        return _end_game(session)

    # ── Explicit hint request (costs 1 attempt) ─────────────────
    if user_input.lower().strip() in _HINT_COMMANDS:
        hints_used = session.trail.count("hint")
        max_hints = session.max_attempts - 1  # reserve at least 1 attempt for an answer
        if hints_used >= max_hints:
            return _snapshot(
                session,
                type="cheating",
                message="You've used all your hints — save your last attempt for an answer!",
            )

        session.attempts += 1
        session.trail.append("hint")
        hint, idx = get_next_hint(q.hints, session.unlocked_pathway)
        if idx not in session.unlocked_pathway:
            session.unlocked_pathway.append(idx)

        if session.max_attempts - session.attempts == 0:
            return _end_game(session)

        return _snapshot(session, type="hint", message=hint, hint_text=hint)

    # ── Cheating detection (does NOT cost an attempt) ────────────
    intent = classify_intent(user_input)
    if intent == IntentEnum.CHEATING:
        return _snapshot(session, type="cheating", message=CHEATING_RESPONSE)

    # ── Answer submission (costs 1 attempt) ──────────────────────
    session.attempts += 1
    evaluation = evaluate_answer(q.full_body, user_input, q.answer_key, q.hints)

    # Auto-unlock the hint most relevant to the user's attempt
    unlocked_new_hint = False
    if evaluation.hint_index != -1:
        idx = evaluation.hint_index
        if 0 <= idx < len(q.hints) and idx not in session.unlocked_pathway:
            session.unlocked_pathway.append(idx)
            unlocked_new_hint = True

    if evaluation.status == "solved":
        session.solved = True
        session.trail.append("solved")
        return _end_game(session)

    # Good answer = unlocked a new hint (on the right track); bad = didn't
    session.trail.append("good" if unlocked_new_hint else "bad")

    if session.max_attempts - session.attempts == 0:
        return _end_game(session)

    hint_text = (
        q.hints[evaluation.hint_index]
        if 0 <= evaluation.hint_index < len(q.hints)
        else None
    )

    return _snapshot(
        session,
        type="feedback",
        message=evaluation.rationale,
        hint_text=hint_text,
    )


def _end_game(session: GameSession) -> TurnResult:
    q = session.question
    summary = generate_summary(
        q.full_body, q.answer_key, q.hints, session.unlocked_pathway, session.solved
    )
    medals = evaluate_medals(session)
    return _snapshot(
        session,
        type="summary",
        message=summary.feedback,
        summary_feedback=summary.feedback,
        trail_string=session.generate_trail_string(),
        medals=medals,
    )
