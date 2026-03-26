from datetime import datetime, timezone
import anthropic

from puzzle.puzzle_service import PuzzleService
from session.models import SessionState
from session.session_service import SessionService
from skills.answer_evaluation import evaluate_answer
from skills.intent_classification import classify_intent, IntentEnum
from .models import OrchestratorResponse


class OrchestratorService:
    def __init__(self, puzzle_service: PuzzleService, session_service: SessionService):
        self._puzzle_service = puzzle_service
        self._session_service = session_service
        self._client = anthropic.Anthropic()

    def start_session(self, mode) -> SessionState:
        puzzle = self._puzzle_service.get_today_puzzle(mode=mode)
        return self._session_service.create_session(puzzle_id=puzzle.id, mode=mode)

    def handle_message(self, session_id: str, user_message: str) -> OrchestratorResponse:
        self._check_timer_expiry(session_id)
        session = self._session_service.get_session(session_id)
        puzzle = self._puzzle_service.get_puzzle_by_id(session.puzzle_id)

        if session.status != "active":
            return OrchestratorResponse(
                reply=f"This session is already {session.status}.",
                session=session,
            )

        if not self._session_service.has_remaining_prompts(session_id):
            session = self._session_service.mark_expired(session_id)
            return OrchestratorResponse(
                reply="You've used all your prompts. Click the envelope to see the summary.",
                session=session,
            )

        # classify intent first — cheating check does not cost a prompt
        intent = classify_intent(self._client, user_message)
        if intent == IntentEnum.CHEATING:
            return OrchestratorResponse(
                reply="I can't give you the answer directly — try working through it!",
                session=session,
                was_moderated=True,
            )

        session = self._session_service.add_user_message(session_id, user_message)
        session = self._session_service.increment_prompt_count(session_id)

        conversation_history = [{"role": m.role, "content": m.content} for m in session.messages]
        evaluation = evaluate_answer(
            client=self._client,
            question=puzzle.description,
            code=puzzle.code_snippet,
            answer_key=puzzle.canonical_answer,
            hints=puzzle.hints,
            conversation_history=conversation_history,
        )

        # auto-reveal hint if evaluation identified a relevant one
        newly_revealed = []
        if evaluation.hint_index != -1 and evaluation.hint_index not in session.revealed_hints:
            session = self._session_service.reveal_hint(session_id, evaluation.hint_index)
            newly_revealed = [evaluation.hint_index]

        reply = evaluation.reply

        if evaluation.status == "solved":
            session = self._session_service.mark_solved(session_id)
            session = self._session_service.push_trail(session_id, "solved")
        else:
            trail_entry = "hint" if newly_revealed else "bad"
            session = self._session_service.push_trail(session_id, trail_entry)
            if not self._session_service.has_remaining_prompts(session_id):
                session = self._session_service.mark_expired(session_id)
                reply += "\n\nYou've used all your prompts. Click the envelope to see the summary."

        session = self._session_service.add_agent_message(session_id, reply)
        return OrchestratorResponse(
            reply=reply,
            session=session,
            newly_revealed_hints=newly_revealed,
        )

    def request_hint(self, session_id: str) -> OrchestratorResponse:
        """Called when user clicks 'Give me a hint'. Costs a prompt, no Claude call needed."""
        self._check_timer_expiry(session_id)
        session = self._session_service.get_session(session_id)
        puzzle = self._puzzle_service.get_puzzle_by_id(session.puzzle_id)

        if session.status != "active":
            return OrchestratorResponse(
                reply=f"This session is already {session.status}.",
                session=session,
            )

        if not self._session_service.has_remaining_prompts(session_id):
            session = self._session_service.mark_expired(session_id)
            return OrchestratorResponse(
                reply="You've used all your prompts. Click the envelope to see the summary.",
                session=session,
            )

        next_index = next(
            (i for i in range(len(puzzle.hints)) if i not in session.revealed_hints),
            None,
        )

        if next_index is None:
            return OrchestratorResponse(
                reply="You've already unlocked all available hints.",
                session=session,
            )

        session = self._session_service.increment_prompt_count(session_id)
        session = self._session_service.increment_hint_count(session_id)
        session = self._session_service.reveal_hint(session_id, next_index)
        session = self._session_service.push_trail(session_id, "hint")

        reply = puzzle.hints[next_index]
        session = self._session_service.add_agent_message(session_id, reply)

        return OrchestratorResponse(
            reply=reply,
            session=session,
            newly_revealed_hints=[next_index],
        )

    # --- private ---

    def _check_timer_expiry(self, session_id: str) -> bool:
        session = self._session_service.get_session(session_id)
        if session.status == "active" and datetime.now(timezone.utc) > session.expires_at:
            self._session_service.mark_expired(session_id)
            return True
        return False
