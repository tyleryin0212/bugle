from pydantic import BaseModel, Field
from dotenv import load_dotenv
from openai import OpenAI
import os

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL_ID = "gpt-4o-mini"


class AnswerEvaluation(BaseModel):
    """
    Defines the expected response schema for the hint-based answer evaluation.
    """

    hint: str = Field(
        description="The selected hint string, or 'max' if the user's answer is correct"
    )
    rationale: str = Field(
        description="Explanation of why the user's attempt is on the right track or why it is correct"
    )
    status: str = Field(
        description="Either 'attempting' if user is working towards the solution, or 'solved' if user's answer is correct"
    )


prompt_evaluation = """
You are evaluating a user's answer attempt in a coding bug-finding puzzle game.

<question>
{question}
</question>

<correct_answer>
{answer_key}
</correct_answer>

<user_attempt>
{user_attempt}
</user_attempt>

<available_hints>
{hints}
</available_hints>

Your task:
1. Check if the user's attempt matches or is equivalent to the correct_answer. The user's answer may be phrased as code, a description, or a partial fix — treat them as correct if they identify the same root cause or fix, even if worded differently. If correct, return:
   - status: "solved"
   - hint: "max"
   - rationale: A brief explanation of why their answer is correct

2. If the user's attempt is not correct, return:
   - status: "attempting"
   - hint: Return the EXACT hint string from available_hints that best matches their attempt, copied exactly as written with no numbering prefix
   - rationale: In one sentence, acknowledge the general area the user is exploring without referencing the correct fix, correct value, or what they should change. Never say what the answer is or should be.

Consider:
- Does the user identify the correct area/component?
- Is their reasoning aligned with the bug?
- Are they heading in the right direction?
- Match hints based on the CONCEPT the user is exploring, not keyword overlap. For example, mentioning "right" in the context of "right -= 1" is about loop iteration, not initialization.

Important: The rationale must NEVER describe the correct fix, reference the correct value, or explain what the answer should be. Only acknowledge the concept or area the user is exploring.
""".strip()


def evaluate_answer(
    question: str, user_attempt: str, answer_key: str, hints: list[str]
) -> AnswerEvaluation:
    """
    Evaluate a user's answer attempt against the correct answer and available hints.

    Args:
        question: The puzzle question/problem
        user_attempt: The user's attempted answer
        answer_key: The correct answer to check against
        hints: List of hint strings available to select from

    Returns:
        Answer Evaluation containing hint, rationale, and status ("attempting" or "solved")
    """
    # Format hints as a numbered list
    hints_formatted = "\n".join(f"{i + 1}. {hint}" for i, hint in enumerate(hints))

    prompt = prompt_evaluation.format(
        question=question,
        answer_key=answer_key,
        user_attempt=user_attempt,
        hints=hints_formatted,
    )

    response = client.beta.chat.completions.parse(
        model=MODEL_ID,
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
        response_format=AnswerEvaluation,
    )

    return response.choices[0].message.parsed


if __name__ == "__main__":
    question = "Find the bug in this code that calculates the sum of an array"
    answer_key = "The bug is in the loop condition where it uses '<=' instead of '<', causing an index out of bounds error"

    hints = [
        "Check the loop boundaries and conditions",
        "Look at the array indexing and how it accesses elements",
        "Consider off-by-one errors in the loop logic",
        "Examine the comparison operators used in conditions",
    ]

    attempts = [
        "The bug is in the loop, specifically the condition part",
        "I think there's a problem with how the sum is calculated",
        "The loop condition '<=' should be '<'",
        "The bug is in the loop condition where it uses '<=' instead of '<', causing an index out of bounds error",
    ]

    evaluations = []
    for attempt in attempts:
        eval_result = evaluate_answer(question, attempt, answer_key, hints)
        evaluations.append(eval_result)

    for i, (attempt, evaluation) in enumerate(zip(attempts, evaluations), start=1):
        print(f"Attempt {i}: {attempt}")
        print(f"  Hint: {evaluation.hint}")
        print(f"  Rationale: {evaluation.rationale}")
        print(f"  Status: {evaluation.status}")
        print()
