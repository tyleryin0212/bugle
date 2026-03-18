from pydantic import BaseModel, Field
from dotenv import load_dotenv
from openai import OpenAI
import os

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL_ID = "gpt-4o-mini"


class SummaryResult(BaseModel):
    """
    Defines the expected response schema for the hint-based answer evaluation.
    """

    hint: str = Field(
        description="The selected hint string, or 'max' if the user's answer is correct"
    )
    rationale: str = Field(
        description="Explanation of why the user's attempt is on the right track or why it is correct"
    )


prompt_summary = """
You are summarizing a player's performance in a coding bug-finding puzzle game.

<question>
{question}
</question>

<correct_answer>
{answer_key}
</correct_answer>

<all_hints>
{all_hints
</all_hints>

<unlocked_hint_pathway>
{pathway}
</unlocked_hint_pathway>

<solved>
{solved}
</solved>

Your task:
1. Review the player's hint pathway- the ordered sequence of hints they unlocked. 
2. Write personalized feedback that: 
- If solved: Celebrates their success and highlihts how their pathway led them to the answer.
- If not solved: Explain where they got stuck based on their highest hint unlocked, what concepts they were close to understanding, and how the remaining hints would have guided them to the answer.
3. Keep the tone encouraging and educational.
""".strip()


def generate_summary(
    question: str,
    answer_key: str,
    all_hints: list[str],
    unlocked_pathway: list[int],
    solved: bool,
) -> SummaryResult:
    """
    Generate a summary of the player's puzzle attempt.

    Args:
        question: The puzzle question/problem
        answer_key: The correct answer
        all_hints: Full ordered list of all available hints
        unlocked_pathway: Ordered list of hint indices unlocked during the session
        solved: Whether the player solved the puzzle

    Returns:
        SummaryResult containing pathway, feedback, and solved status
    """
    all_hints_formatted = "\n".join(f"{i}. {h}" for i, h in enumerate(all_hints))
    pathway_formatted = (
        " -> ".join(f"[{i}] {all_hints[i]}" for i in unlocked_pathway)
        if unlocked_pathway
        else "No hints unlocked"
    )
    if solved:
        pathway_formatted += " -> [SOLVED]"

    prompt = prompt_summary.format(
        question=question,
        answer_key=answer_key,
        all_hints=all_hints_formatted,
        pathway=pathway_formatted,
        solved=solved,
    )

    response = client.beta.chat.completions.parse(
        model=MODEL_ID,
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
        response_format=SummaryResult,
    )

    result = response.choices[0].message.parsed
    result.pathway = unlocked_pathway  # always use ground truth, not LLM-generated
    return result


if __name__ == "__main__":
    question = "Find the bug in this code that calculates the sum of an array"
    answer_key = "The bug is in the loop condition where it uses '<=' instead of '<', causing an index out of bounds error"

    hints = [
        "Check the loop boundaries and conditions",
        "Look at the array indexing and how it accesses elements",
        "Consider off-by-one errors in the loop logic",
        "Examine the comparison operators used in conditions",
    ]

    # Scenario 1: Player solved it after unlocking hints 0 and 2
    result = generate_summary(question, answer_key, hints, [0, 2], solved=True)
    print("=== Solved ===")
    print(f"Pathway: {result.pathway}")
    print(f"Feedback: {result.feedback}")
    print()

    # Scenario 2: Player ran out of attempts, got through hints 0 and 1
    result = generate_summary(question, answer_key, hints, [0, 1], solved=False)
    print("=== Not Solved ===")
    print(f"Pathway: {result.pathway}")
    print(f"Feedback: {result.feedback}")
    print()

    # Scenario 3: Solved on first try, no hints needed
    result = generate_summary(question, answer_key, hints, [], solved=True)
    print("=== Solved First Try ===")
    print(f"Pathway: {result.pathway}")
    print(f"Feedback: {result.feedback}")
