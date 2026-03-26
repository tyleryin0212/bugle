import json
from pydantic import BaseModel, Field
import anthropic


class AnswerEvaluation(BaseModel):
    hint_index: int = Field(
        description="0-based index of the best matching hint, or -1 if the answer is correct"
    )
    reply: str = Field(
        description="Warm, conversational coaching response shown directly to the user"
    )
    status: str = Field(
        description="'solved' if the user identified the bug, 'attempting' otherwise"
    )


_PROMPT = """
You are a debugging coach running a puzzle game. The user is trying to identify a bug or system design flaw.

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
1. If the user's attempt matches or is equivalent to the correct answer (even loosely worded, different language, partial fix):
   - status: "solved"
   - hint_index: -1
   - reply: warm confirmation that they got it, briefly explain why they are correct

2. If not correct:
   - status: "attempting"
   - hint_index: 0-based index of the hint most relevant to what the user is exploring
   - reply: encouraging coaching response that nudges them in the right direction WITHOUT revealing the answer. Acknowledge what they got right, ask a question to guide their thinking.

Rules:
- Language-agnostic equivalents count as correct
- Never state or imply the correct fix in the reply
- Keep replies concise (2-3 sentences max)

Respond ONLY with valid JSON matching this schema:
{{"hint_index": <int>, "reply": "<string>", "status": "<string>"}}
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

    raw = response.content[0].text.strip()
    # strip markdown code fences if the model wrapped the JSON
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    try:
        data = json.loads(raw)
        return AnswerEvaluation(**data)
    except (json.JSONDecodeError, KeyError, ValueError):
        return AnswerEvaluation(hint_index=-1, reply=raw, status="attempting")
