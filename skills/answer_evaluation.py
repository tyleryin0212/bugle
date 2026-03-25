import json
from pydantic import BaseModel, Field
import anthropic


class AnswerEvaluation(BaseModel):
    hint_index: int = Field(
        description="0-based index of the best matching hint, or -1 if the answer is correct"
    )
    rationale: str = Field(
        description="One sentence acknowledging what the user is exploring, never revealing the answer"
    )
    status: str = Field(
        description="'solved' if the user identified the bug, 'attempting' otherwise"
    )


_PROMPT = """
You are evaluating a user's answer attempt in a bug-finding puzzle game. The puzzle may involve code in any language or a system-design problem.

<question>
{question}
</question>

<code>
{code}
</code>

<correct_answer>
{answer_key}
</correct_answer>

<available_hints>
{hints}
</available_hints>

Your task:
1. If the user's attempt matches or is equivalent to the correct answer (even loosely worded, different language, partial fix), return:
   - status: "solved"
   - hint_index: -1
   - rationale: brief confirmation of why they are correct

2. If not correct, return:
   - status: "attempting"
   - hint_index: 0-based index of the hint most relevant to what the user is exploring
   - rationale: one sentence acknowledging their direction WITHOUT revealing the answer or fix

Language-agnostic equivalents count as correct. Never describe the correct fix in the rationale.

Respond ONLY with valid JSON matching this schema:
{{"hint_index": <int>, "rationale": "<string>", "status": "<string>"}}
""".strip()


def evaluate_answer(
    client: anthropic.Anthropic,
    question: str,
    code: str | None,
    answer_key: str,
    hints: list[str],
    conversation_history: list[dict],
) -> AnswerEvaluation:
    hints_formatted = "\n".join(f"{i}. {h}" for i, h in enumerate(hints))

    system_prompt = _PROMPT.format(
        question=question,
        code=code or "N/A",
        answer_key=answer_key,
        hints=hints_formatted,
    )

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        system=system_prompt,
        messages=conversation_history,
    )

    try:
        data = json.loads(response.content[0].text)
        return AnswerEvaluation(**data)
    except (json.JSONDecodeError, KeyError, ValueError):
        return AnswerEvaluation(hint_index=-1, rationale=response.content[0].text, status="attempting")
