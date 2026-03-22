import httpx
from puzzle.models import Puzzle, Difficulty
import anthropic
import uuid
import json


_GITHUB_SEARCH_URL = "https://api.github.com/search/issues"

_KNOWN_REPOS = {
    "easy": [
        "django/django",
        "psf/requests",
        "pallets/flask",
    ],
    "hard": [
        "python/cpython",
        "torvalds/linux",
        "kubernetes/kubernetes",
    ],
}


def fetch_real_bug(
    client: anthropic.Anthropic,
    difficulty: Difficulty,
    language: str = "python",
    github_token: str | None = None,
) -> Puzzle:
    """
    Fetches a real bug from GitHub and uses Claude to turn it into a Bugle puzzle.
    """
    issue = _fetch_github_issue(difficulty, language, github_token)
    return _convert_to_puzzle(client, issue, difficulty, language)


def _fetch_github_issue(
    difficulty: Difficulty,
    language: str,
    github_token: str | None,
) -> dict:
    repos = _KNOWN_REPOS[difficulty]
    repo = repos[0]  # can be randomized later

    headers = {"Accept": "application/vnd.github+json"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    params = {
        "q": f"repo:{repo} label:bug is:closed language:{language}",
        "sort": "updated",
        "per_page": 10,
    }

    response = httpx.get(_GITHUB_SEARCH_URL, headers=headers, params=params)
    response.raise_for_status()

    items = response.json().get("items", [])
    if not items:
        raise ValueError(f"No bugs found for repo {repo}")

    # pick the first result for now
    issue = items[0]
    return {
        "title": issue["title"],
        "body": issue.get("body") or "",
        "url": issue["html_url"],
        "repo": repo,
    }


def _convert_to_puzzle(
    client: anthropic.Anthropic,
    issue: dict,
    difficulty: Difficulty,
    language: str,
) -> Puzzle:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system="""You are converting a real GitHub bug report into a debugging puzzle for a learning platform.
Return ONLY valid JSON matching this structure exactly:
{
  "title": "short puzzle title",
  "description": "scenario description for the user (do not reveal the answer)",
  "code_snippet": "minimal code that demonstrates the bug (or null)",
  "canonical_answer": "the full correct answer",
  "accepted_answers": ["phrase1", "phrase2"],
  "hints": ["easiest hint", "medium hint", "hardest hint"],
  "tags": ["tag1", "tag2"]
}""",
        messages=[{
            "role": "user",
            "content": f"""Convert this GitHub bug report into a puzzle:

Title: {issue['title']}
Repo: {issue['repo']}
Body: {issue['body'][:2000]}

Difficulty: {difficulty}
Language: {language}"""
        }],
    )

    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```", 2)[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    data = json.loads(raw)

    return Puzzle(
        id=str(uuid.uuid4()),
        title=data["title"],
        description=data["description"],
        code_snippet=data.get("code_snippet"),
        canonical_answer=data["canonical_answer"],
        accepted_answers=data.get("accepted_answers", []),
        hints=data.get("hints", []),
        difficulty=difficulty,
        language=language,
        tags=data.get("tags", []),
    )
