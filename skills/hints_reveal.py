import json
from typing import List
import anthropic


def get_hints_to_reveal(
    client: anthropic.Anthropic,
    user_message: str,
    hints: List[str],
    already_revealed: List[int],
) -> List[int]:
    """
    Given a user message and a list of hints, returns the indices of hints
    that the user's message conceptually touched on (auto-reveal for free).
    Already revealed hints are excluded.
    """
    unrevealed = [
        {"index": i, "hint": h}
        for i, h in enumerate(hints)
        if i not in already_revealed
    ]

    if not unrevealed:
        return []

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=128,
        system="""You are evaluating whether a user's debugging message touches on concepts covered by specific hints.
Return ONLY a JSON array of hint indices (integers) that the user's message conceptually covers.
If none apply, return an empty array: []""",
        messages=[{
            "role": "user",
            "content": f"""User message: "{user_message}"

Hints to check:
{json.dumps(unrevealed, indent=2)}

Which hint indices does the user's message touch on? Return only a JSON array, e.g. [0, 2]"""
        }],
    )

    try:
        return json.loads(response.content[0].text)
    except (json.JSONDecodeError, ValueError):
        return []
