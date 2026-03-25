import pytest
from models.question import Question


@pytest.fixture
def sample_hints():
    return [
        "Check the loop boundaries and conditions",
        "Look at the array indexing and how it accesses elements",
        "Consider off-by-one errors in the loop logic",
        "Examine the comparison operators used in conditions",
    ]


@pytest.fixture
def easy_question(sample_hints):
    return Question(
        id="easy_001",
        difficulty="easy",
        type="code",
        language="python",
        title="The Off-By-One Palindrome",
        body="A function that checks whether a string is a palindrome crashes.",
        code_snippet="def is_palindrome(s): ...",
        answer_key="right should be initialized to len(s) - 1, not len(s)",
        hints=sample_hints,
        accepted_answers=["right should be len(s) - 1"],
        tags=["off-by-one", "string"],
    )


@pytest.fixture
def hard_question():
    return Question(
        id="hard_001",
        difficulty="hard",
        type="diagram",
        language="python",
        title="Missing Cache Invalidation",
        body="A system serves stale data after updates.",
        answer_key="Add cache invalidation on write path",
        hints=["Think about caching", "Consider write-through vs write-back"],
        tags=["caching", "system-design"],
    )
