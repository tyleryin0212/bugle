from skills.hint_generation import get_next_hint


class TestGetNextHint:
    def test_no_hints_unlocked(self, sample_hints):
        hint, idx = get_next_hint(sample_hints, [])
        assert idx == 0
        assert hint == sample_hints[0]

    def test_first_unlocked_returns_second(self, sample_hints):
        hint, idx = get_next_hint(sample_hints, [0])
        assert idx == 1

    def test_gap_filling(self, sample_hints):
        """If hints 0 and 2 are unlocked, the next should be 1 (gap fill)."""
        hint, idx = get_next_hint(sample_hints, [0, 2])
        assert idx == 1
        assert hint == sample_hints[1]

    def test_gap_filling_reverse_order(self, sample_hints):
        """Unlocked [2, 0] should still fill gap at index 1."""
        hint, idx = get_next_hint(sample_hints, [2, 0])
        assert idx == 1

    def test_all_unlocked_returns_last(self, sample_hints):
        hint, idx = get_next_hint(sample_hints, [0, 1, 2, 3])
        assert idx == len(sample_hints) - 1
        assert hint == sample_hints[-1]

    def test_sequential_unlock(self, sample_hints):
        """Simulate unlocking hints one by one."""
        unlocked = []
        for expected_idx in range(len(sample_hints)):
            hint, idx = get_next_hint(sample_hints, unlocked)
            assert idx == expected_idx
            unlocked.append(idx)

    def test_single_hint_pool(self):
        hints = ["Only one hint"]
        hint, idx = get_next_hint(hints, [])
        assert idx == 0
        # All unlocked — returns same hint
        hint, idx = get_next_hint(hints, [0])
        assert idx == 0
