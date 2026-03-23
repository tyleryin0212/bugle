def get_next_hint(hints: list[str], unlocked_hints: list[int]) -> str:
    """
    Get the next hint that has not been unlocked yet.

    Args:
        hints: List of all available hints
        unlocked_hints: List of hints that have already been unlocked

    Returns:
        The next hint to unlock, or "max" if all hints are unlocked
    """
    if not unlocked_hints:
        return (hints[0], 0)

    # Find the lowest-index hint not yet unlocked (fills gaps instead of
    # skipping everything below the highest unlock).
    for i in range(len(hints)):
        if i not in unlocked_hints:
            return (hints[i], i)

    # All hints already unlocked — return the last one again.
    last_index = len(hints) - 1
    return (hints[last_index], last_index)


if __name__ == "__main__":
    hints = [
        "Check the loop boundaries and conditions",
        "Look at the array indexing and how it accesses elements",
        "Consider off-by-one errors in the loop logic",
        "Examine the comparison operators used in conditions",
    ]

    # No hints unlocked yet
    hint, idx = get_next_hint(hints, [])
    print(f"No hints unlocked  -> [{idx}] {hint}")

    # Only hint 0 unlocked
    hint, idx = get_next_hint(hints, [0])
    print(f"Unlocked: [0]      -> [{idx}] {hint}")

    # Hints 0 and 2 unlocked (skipped 1), should still go to 3
    hint, idx = get_next_hint(hints, [0, 2])
    print(f"Unlocked: [0, 2]   -> [{idx}] {hint}")

    # All hints unlocked, should return last hint again
    hint, idx = get_next_hint(hints, [0, 1, 2, 3])
    print(f"Unlocked: [0,1,2,3]-> [{idx}] {hint}")
