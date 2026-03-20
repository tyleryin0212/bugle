from models.question import Question
from session.session_service import GameSession
from skills.intent_classification import classify_intent, IntentEnum
from skills.answer_evaluation import evaluate_answer
from skills.hint_generation import get_next_hint
from skills.summary import generate_summary, SummaryResult

CHEATING_RESPONSE = "I can't give you the answer directly — try working through it!"


def process_turn(session: GameSession, user_input: str) -> str | SummaryResult:
    """
    Processes a single player turn and returns a response string or SummaryResult if the game ends.

    Args:
        session: The current game session state
        user_input: The player's raw input

    Returns:
        A string response for mid-game turns, or a SummaryResult when the game ends
    """
    q = session.question

    if session.is_over:
        return generate_summary(
            q.body, q.answer_key, q.hints, session.unlocked_pathway, session.solved
        )

    intent = classify_intent(user_input)

    if intent == IntentEnum.CHEATING:
        return CHEATING_RESPONSE

    if intent == IntentEnum.ASKING_HINT:
        hint, idx = get_next_hint(q.hints, session.unlocked_pathway)
        if idx not in session.unlocked_pathway:
            session.unlocked_pathway.append(idx)
        return f"Hint: {hint}"

    if intent == IntentEnum.SUBMIT_ANSWER:
        session.attempts += 1
        evaluation = evaluate_answer(q.body, user_input, q.answer_key, q.hints)

        if evaluation.hint != "max":
            # Strip any "N. " prefix the LLM may have added
            clean_hint = (
                evaluation.hint.split(". ", 1)[-1]
                if ". " in evaluation.hint
                else evaluation.hint
            )
            matched_idx = next(
                (i for i, h in enumerate(q.hints) if h == clean_hint), None
            )
            if matched_idx is not None:
                session.unlocked_pathway.append(matched_idx)

        if evaluation.status == "solved":
            session.solved = True
            return generate_summary(
                q.body, q.answer_key, q.hints, session.unlocked_pathway, session.solved
            )

        attempts_left = session.max_attempts - session.attempts
        if attempts_left == 0:
            return generate_summary(
                q.body, q.answer_key, q.hints, session.unlocked_pathway, session.solved
            )

        return (
            f"{evaluation.rationale}\n"
            f"Hint: {evaluation.hint}\n"
            f"Attempts remaining: {attempts_left}"
        )


def run_cli():
    question = Question(
        body="""Find the bug in this Python function that checks whether a string is a palindrome:

def is_palindrome(s: str) -> bool:
    left = 0
    right = len(s)

    while left < right:
        if s[left] != s[right]:
            return False
        left += 1
        right -= 1

    return True
""",
        answer_key="right should be initialized to len(s) - 1, not len(s)",
        hints=[
            "Think about how Python indexes strings and where the valid index range ends",
            "Look at how 'right' is initialized relative to the length of the string",
            "Consider what happens when s[right] is accessed on the first iteration",
            "len(s) returns the count of characters, but the last valid index is one less than that",
        ],
        difficulty="easy",
    )

    session = GameSession(question)

    print("=== Bug Finder ===")
    print(f"Question: {question.body}")
    print(f"You have {session.max_attempts} attempts. Good luck!\n")

    while not session.is_over:
        user_input = input("Your answer or request: ").strip()
        if not user_input:
            continue

        response = process_turn(session, user_input)

        if isinstance(response, SummaryResult):
            print("\n=== Game Over ===")
            print(f"Solved: {session.solved}")
            print(f"Hint pathway: {response.pathway}")
            print(f"Feedback: {response.feedback}")
            break
        else:
            print(f"\n{response}\n")


if __name__ == "__main__":
    run_cli()
