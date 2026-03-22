from dotenv import load_dotenv
load_dotenv()

from puzzle.puzzle_service import PuzzleService
from session.session_service import SessionService
from orchestrator.orchestrator_service import OrchestratorService


def main():
    print("=== Bugle - Interactive Debug Puzzle ===\n")
    print("Mode? (easy/hard): ", end="")
    mode = input().strip().lower()
    if mode not in ("easy", "hard"):
        mode = "easy"

    puzzle_service = PuzzleService()
    session_service = SessionService()
    orchestrator = OrchestratorService(puzzle_service, session_service)
    session = orchestrator.start_session(mode=mode)
    puzzle = puzzle_service.get_puzzle_by_id(session.puzzle_id)

    print("\n" + "=" * 50)
    print(f"PUZZLE: {puzzle.title}")
    print(f"\n{puzzle.description}")
    if puzzle.code_snippet:
        print(f"\nCODE:\n{puzzle.code_snippet}")
    print(f"\nHints available: {len(puzzle.hints)} (locked)")
    print(f"Prompts remaining: {5 - session.prompt_count}/5")
    print("=" * 50)
    print("\nCommands: 'hint' to reveal next hint, 'give up' to end, or just type your answer.\n")

    while True:
        session = session_service.get_session(session.session_id)

        if session.status != "active":
            break

        prompts_left = 5 - session.prompt_count
        user_input = input(f"[{prompts_left} prompts left] You: ").strip()

        if not user_input:
            continue

        if user_input.lower() == "hint":
            response = orchestrator.request_hint(session.session_id)
        elif user_input.lower() == "give up":
            response = orchestrator.give_up(session.session_id)
        else:
            response = orchestrator.handle_message(session.session_id, user_input)

        print(f"\nBugle: {response.reply}")

        if response.newly_revealed_hints:
            print(f"\n[Hint panel updated — hints {response.newly_revealed_hints} unlocked]")

        if response.session.status == "solved":
            print(f"\nFinal score: {response.session.final_score}/100")
            break
        elif response.session.status in ("gave_up", "expired"):
            break

        print()


if __name__ == "__main__":
    main()
