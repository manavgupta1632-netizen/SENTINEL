from scripts.mot15_switches import changes, crossing_score, crossings


def test_gap_trace_distinguishes_reassignment_and_annotation_breaks():
    rows = [
        ({"a", "b"}, set(), set(), {"a": 0, "b": 1}, {0, 1}),
        ({"a"}, {"a"}, {"a"}, {}, set()),
        ({"a"}, set(), set(), {"a": 1}, {1}),
        ({"a"}, set(), set(), {"a": 2}, {1, 2}),
        (set(), set(), set(), {}, set()),
        ({"a"}, set(), set(), {"a": 3}, {3}),
    ]
    gap, adjacent = changes(rows)
    assert gap["gap"] == gap["strong"] == gap["proposal"] == 1
    assert gap["new_previously_other"] and gap["old"] == 0
    assert adjacent["gap"] == 0 and adjacent["old_visible"]


def test_crossing_touch_and_absence():
    left = {"a": (0, 0, 2, 2)}
    mid = {"a": (4, 0, 6, 2)}
    right = {"a": (8, 0, 10, 2)}
    assert crossings([left, mid, left, mid, right, {}, left], 10) == [("a", 4, True)]


def test_crossing_requires_label_direction_time_and_unique_match():
    ref = [("a", 4, True)]
    score = crossing_score(ref, [("b", 4, True), ("a", 4, False), ("a", 7, True)])
    assert score["tp"] == 0
    score = crossing_score(ref, [("a", 2, True), ("a", 4, True)])
    assert score["tp"] == score["fp"] == 1
