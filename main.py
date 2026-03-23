from puzzle.puzzle_service import load_questions, get_daily_pair
from session.session_service import GameSession
from orchestrator.router import process_turn
from models.turn_result import TurnResult


# ── Display helpers ──────────────────────────────────────────────

def display_header():
    print("\n" + "=" * 50)
    print("  BUGLE — Daily Debugging Puzzles")
    print("=" * 50)


def display_question(question):
    print(f"\n{'─' * 50}")
    print(f"  {question.title}")
    print(f"  Difficulty: {question.difficulty.upper()} | Language: {question.language}")
    print(f"{'─' * 50}")
    print(f"\n{question.body}")
    if question.code_snippet:
        print(f"\n{question.code_snippet}")
    print()


def format_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def display_turn(result: TurnResult):
    """Format and print a mid-game TurnResult."""
    if result.type == "cheating":
        print(f"\n{result.message}\n")
        return

    parts = []
    if result.message:
        parts.append(result.message)
    if result.hint_text:
        parts.append(f"Hint: {result.hint_text}")
    parts.append(f"Attempts remaining: {result.attempts_remaining}")
    print(f"\n{chr(10).join(parts)}\n")


def display_summary(session: GameSession, result: TurnResult):
    """Format and print the end-of-game summary."""
    q = session.question
    print(f"\n{'=' * 50}")
    print("  GAME OVER")
    print(f"{'=' * 50}")
    print(f"  Solved:    {'Yes' if result.solved else 'No'}")
    print(f"  Attempts:  {session.attempts}/{session.max_attempts}")
    elapsed = session.time_limit - session.time_remaining
    print(f"  Time used: {format_time(elapsed)}/{format_time(session.time_limit)}")
    print(f"  Hints:     {len(result.unlocked_pathway)}/{len(q.hints)} unlocked")
    print(f"{'─' * 50}")
    print(f"\n{result.summary_feedback}\n")

    # Wordle-style shareable trail
    if result.trail_string:
        lines = result.trail_string.split("\n")
        print(f"{'─' * 50}")
        print("  Share your trail:\n")
        print(f"  {lines[0]}")
        print(f"  {lines[1]}")
        print()
        print("  🟧 close  🟦 off track  🟨 hint  🟩 solved")
        print(f"{'─' * 50}\n")


# ── Question selection ───────────────────────────────────────────

def choose_question():
    """Let the user pick a difficulty and question. Returns a Question."""
    print("\nChoose a mode:")
    print("  1. Easy   (code debugging — 5 min, 5 attempts)")
    print("  2. Hard   (system design — 20 min, 10 attempts)")
    print("  3. Daily Puzzle (one easy + one hard, like Wordle)")

    choice = input("\nSelect [1/2/3]: ").strip()

    if choice == "3":
        return _daily_flow()
    elif choice in ("1", "2"):
        difficulty = "easy" if choice == "1" else "hard"
        return _pick_from_list(difficulty)
    else:
        print("Invalid choice, defaulting to Easy.")
        return _pick_from_list("easy")


def _daily_flow():
    easy_q, hard_q = get_daily_pair()
    print(f"\nToday's Daily Puzzles:")
    print(f"  Easy: {easy_q.title}")
    print(f"  Hard: {hard_q.title}")
    sub = input("\nWhich one? [e/h]: ").strip().lower()
    return easy_q if sub == "e" else hard_q


def _pick_from_list(difficulty: str):
    questions = load_questions(difficulty)
    print(f"\nAvailable {difficulty} questions:")
    for i, q in enumerate(questions, 1):
        print(f"  {i}. {q.title}")
    while True:
        raw = input(f"\nSelect [1-{len(questions)}]: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(questions):
            return questions[int(raw) - 1]
        print("Invalid selection, try again.")


# ── Game loop ────────────────────────────────────────────────────

def game_loop(session: GameSession):
    """Run the interactive game loop with timer checks."""
    session.start_timer()

    time_str = format_time(session.time_limit)
    print(f"You have {session.max_attempts} attempts and {time_str}. Good luck!")
    print(f"  Type your answer to submit  |  Type 'hint' to reveal a hint")
    print(f"  Both actions cost 1 attempt.\n")

    while not session.is_over:
        remaining = format_time(session.time_remaining)
        user_input = input(f"[{remaining}] Your answer or request: ").strip()

        # Check if timer expired while waiting for input
        if session.timed_out:
            break

        if not user_input:
            continue

        result = process_turn(session, user_input)

        if result.is_over:
            display_summary(session, result)
            return
        else:
            display_turn(result)

    # If we exited the loop without showing a summary (timeout or max attempts)
    if session.timed_out:
        print("\nTime's up!")
    result = process_turn(session, "")  # session.is_over triggers _end_game
    display_summary(session, result)


# ── Entry point ──────────────────────────────────────────────────

def main():
    display_header()
    question = choose_question()
    display_question(question)
    session = GameSession(question)
    game_loop(session)


if __name__ == "__main__":
    main()
