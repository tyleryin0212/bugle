import json
import anthropic

from puzzle.models import Puzzle
from puzzle.puzzle_service import PuzzleService
from session.models import SessionState
from session.session_service import SessionService, _PROMPT_LIMIT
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

_SCORE_PER_PROMPT = 100 // _PROMPT_LIMIT


class OrchestratorService:
    def __init__(self, puzzle_service: PuzzleService, session_service: SessionService):
        self._puzzle_service = puzzle_service
        self._session_service = session_service
        self._client = anthropic.Anthropic()

    def start_session(self, mode) -> SessionState:
        puzzle = self._puzzle_service.get_today_puzzle(mode=mode)
        return self._session_service.create_session(puzzle_id=puzzle.id, mode=mode)

    def handle_message(self, session_id: str, user_message: str) -> OrchestratorResponse:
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
            score = self._calculate_score(session)
            session = self._session_service.mark_solved(session_id, final_score=score)
            reply += f"\n\nFinal score: {score}/100"
        elif not self._session_service.has_remaining_prompts(session_id):
            session = self._session_service.mark_expired(session_id)
            summary = self._generate_summary(session, puzzle)
            reply = summary

        session = self._session_service.add_agent_message(session_id, reply)
        return OrchestratorResponse(
            reply=reply,
            session=session,
            newly_revealed_hints=newly_revealed,
        )

    def request_hint(self, session_id: str) -> OrchestratorResponse:
        """Called when user clicks 'Give me a hint'. Costs a prompt, no Claude call needed."""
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

    def give_up(self, session_id: str) -> OrchestratorResponse:
        session = self._session_service.get_session(session_id)
        puzzle = self._puzzle_service.get_puzzle_by_id(session.puzzle_id)
        session = self._session_service.mark_gave_up(session_id)
        summary = self._generate_summary(session, puzzle)
        session = self._session_service.add_agent_message(session_id, summary)
        return OrchestratorResponse(reply=summary, session=session)

    # --- private ---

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

    def _generate_summary(self, session: SessionState, puzzle: Puzzle) -> str:
        status_msg = {
            "solved": f"solved it in {session.prompt_count} prompts",
            "gave_up": "gave up",
            "expired": f"ran out of prompts ({session.prompt_count} used)",
        }.get(session.status, "finished")

        response = self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=512,
            system="You are a supportive debugging coach. Be concise and encouraging.",
            messages=[{
                "role": "user",
                "content": f"""The puzzle was: {puzzle.description}
Correct answer: {puzzle.canonical_answer}
The user {status_msg}.

Write a brief session summary:
1. What the bug was
2. Key concepts they should explore further
3. One line of encouragement"""
            }],
        )
        return response.content[0].text

    def _calculate_score(self, session: SessionState) -> int:
        prompts_used = session.prompt_count
        return max(0, 100 - (prompts_used - 1) * _SCORE_PER_PROMPT)
