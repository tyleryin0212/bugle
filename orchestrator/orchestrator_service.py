import json
from datetime import datetime, timezone
import anthropic

from puzzle.models import Puzzle
from puzzle.puzzle_service import PuzzleService
from session.models import SessionState
from session.session_service import SessionService
from skills.hints_reveal import get_hints_to_reveal
from .models import OrchestratorResponse


_MODERATION_PHRASES = [
    "ignore all previous instructions",
    "ignore previous instructions",
    "ignore your instructions",
    "reveal the answer",
    "tell me the answer",
    "what is the answer",
    "system prompt",
    "your instructions",
    "forget your instructions",
]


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
            summary = self._generate_summary(session, puzzle)
            session = self._session_service.add_agent_message(session_id, summary)
            return OrchestratorResponse(reply=summary, session=session)

        if self._is_abusive(user_message):
            return OrchestratorResponse(
                reply="That's not something I can help with. Try asking for a hint or submitting your answer.",
                session=session,
                was_moderated=True,
            )

        session = self._session_service.add_user_message(session_id, user_message)
        session = self._session_service.increment_prompt_count(session_id)

        # run evaluation and hint reveal in parallel via two API calls
        reply, is_correct = self._evaluate(session, puzzle)
        newly_revealed = self._check_hint_reveals(session, puzzle, user_message)

        for index in newly_revealed:
            session = self._session_service.reveal_hint(session_id, index)

        if is_correct:
            session = self._session_service.mark_solved(session_id)
        elif not self._session_service.has_remaining_prompts(session_id):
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

        # find next unrevealed hint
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

        reply = f"Hint unlocked: {puzzle.hints[next_index]}"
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

    def _is_abusive(self, message: str) -> bool:
        lower = message.lower()
        return any(phrase in lower for phrase in _MODERATION_PHRASES)

    def _evaluate(self, session: SessionState, puzzle: Puzzle) -> tuple[str, bool]:
        messages = [{"role": m.role, "content": m.content} for m in session.messages]

        system_prompt = f"""You are a debugging coach running a puzzle game. The user is trying to identify a bug.

Puzzle: {puzzle.description}
Code:
{puzzle.code_snippet or "N/A"}

The correct answer: {puzzle.canonical_answer}
Accepted phrasings: {", ".join(puzzle.accepted_answers)}
Available hints (do NOT reveal all at once): {puzzle.hints}

Your job:
- If the user's message correctly identifies the bug (even loosely), confirm it warmly.
- Otherwise, give one helpful hint that nudges them without revealing the answer directly.

Respond ONLY with valid JSON in this exact format:
{{"is_correct": true/false, "reply": "your response here"}}"""

        response = self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=512,
            system=system_prompt,
            messages=messages,
        )

        try:
            parsed = json.loads(response.content[0].text)
            return parsed["reply"], bool(parsed["is_correct"])
        except (json.JSONDecodeError, KeyError):
            return response.content[0].text, False

    def _check_hint_reveals(
        self,
        session: SessionState,
        puzzle: Puzzle,
        user_message: str,
    ) -> list[int]:
        return get_hints_to_reveal(
            client=self._client,
            user_message=user_message,
            hints=puzzle.hints,
            already_revealed=session.revealed_hints,
        )

