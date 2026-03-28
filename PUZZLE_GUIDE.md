# Bugle Puzzle Generation Guide

This document defines the standards for generating puzzles, hints, concepts, and summaries for Bugle. Follow these guidelines every time new puzzles are created.

---

## Puzzle Structure

Each puzzle has these fields:

```json
{
  "id": "easy-001",
  "title": "...",
  "description": "...",
  "code_snippet": "...",
  "canonical_answer": "...",
  "accepted_answers": [...],
  "hints": [...],
  "difficulty": "easy | hard",
  "tags": [...],
  "language": "python | system-design | ...",
  "concepts": [...],
  "summary": "..."
}
```

---

## Difficulty Guidelines

### Easy
- Real bugs from open-source Python repos (pandas, requests, flask, etc.)
- One clear, specific bug in a short code snippet (5–20 lines)
- Solvable by a junior developer with some reasoning
- Language: Python (usually)
- Examples: missing flag check, wrong comparison, stripped assert, off-by-one

### Hard
- System design flaws or architectural anti-patterns
- No code snippet (or very minimal pseudo-code)
- Requires understanding of distributed systems, databases, caching, auth, etc.
- Language: system-design
- Examples: N+1 queries, thundering herd, auth bottleneck, write amplification

---

## Description

- Describe the **symptom** clearly: what the user observes going wrong
- Include relevant context: what the system does, what happens at scale, what the developer expected
- Do NOT name the solution or hint toward it in the description
- For hard puzzles: describe the architecture, the failure mode, and the scale at which it breaks
- Keep it to 3–5 sentences

---

## Hints

Exactly 3 hints, ordered from vague to specific:

1. **Hint 1**: Nudge the user toward the right area without naming anything specific
2. **Hint 2**: Get more specific — name the mechanism involved, not the fix
3. **Hint 3**: Nearly give it away — name the exact concept/function involved

Example (easy-001):
1. "Works in dev, silent in prod. What's different about how Python runs in production?"
2. "Python's -O flag strips a specific statement type entirely at runtime. Which one?"
3. "assert is stripped by -O. Use if/raise for real input validation."

---

## Concepts

Concepts are **vocabulary cards** shown during the session. They are a glossary, not a hint system.

### Core rule
Concepts explain terms that appear **in the problem description** that a user might not know. They are there to help the user understand the problem, not to teach them the solution.

### What to include
- Technical or domain-specific words that appear in the `description` field
- Terms a non-expert might encounter while reading the problem and not recognize
- Examples: "microservices", "latency", "horizontal scaling", "authentication token", "assert statement", "dtype"

### What NOT to include
- Terms that name the solution (e.g., if JWT is the answer, don't include "JWT")
- Complex solution-specific concepts that don't appear in the description
- Abstract principles not referenced in the problem (e.g., "fail-fast", "denylist validation") unless those exact words appear in the description
- Anything a user could read and immediately know the answer

### Rule of thumb
1. Read the `description` field
2. Pick 3–5 words/phrases a reader might not know
3. Write a plain 1–2 sentence definition for each
4. Ask: "Does this term appear in the description?" If no, don't include it
5. Ask: "Does knowing this term tell the user the answer?" If yes, remove it

### Good examples
| Problem | Bad Concept (not in description / reveals answer) | Good Concept (in description, educational) |
|---|---|---|
| Auth bottleneck fixed by JWT | "JWT (JSON Web Token)" | "Authentication token", "Latency", "Horizontal scaling" |
| Bug caused by os.pathsep | "Path Separator Constant" (too abstract) | "PATH environment variable", "os.pathsep" only if mentioned in description |
| assert stripped by -O | "Fail-fast principle" (not in description) | "assert statement", "Optimization flag (-O)" |

### Format
Each concept has:
- `term`: Short name (3–5 words max), generic enough not to reveal the answer
- `definition`: 1–2 sentences explaining what the term means in context. Can be more specific here.

Aim for 3–5 concepts per puzzle.

---

## Accepted Answers

- List 5–8 paraphrases of the correct answer
- Cover different ways a user might phrase it (casual, technical, partial)
- These are used by the AI evaluator — be generous but accurate
- Do not include wrong answers

---

## Summary

The summary is shown **after** the session ends. It can be detailed and reveal everything.

Structure:
```
**The Bug/Problem:** ...
**The Fix:** ...
**Concepts Explained:**
- **Term**: explanation
- **Term**: explanation
**Explore Further:**
- ...
```

- Use markdown: `**bold**`, `` `code` ``, code blocks
- The fix section should show the corrected code (for easy) or the architectural solution (for hard)
- Concepts Explained can now name the solution directly — the game is over
- Explore Further: 2–3 directions for deeper learning

---

## Tags

3–5 lowercase hyphenated tags describing the bug type and domain.
Examples: `assert`, `input-validation`, `python-optimization`, `JWT`, `stateless-auth`, `microservices`

---

## Summary Checklist Before Adding a Puzzle

- [ ] Description describes the symptom, not the solution
- [ ] Hints go from vague → specific across 3 steps
- [ ] No concept term names the solution directly
- [ ] Concept terms match vocabulary used in the description
- [ ] Accepted answers cover multiple valid phrasings
- [ ] Summary is detailed and educational (shown post-session only)
