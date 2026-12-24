import pytest

from scripts.diagnostics13 import compare_box, sensitivity
from scripts.long_worker13 import intervals


def test_complete_containment_does_not_prove_a_box_match():
    result = compare_box((0, 0, 100, 100), (20, 20, 70, 100))
    assert result == dict(iou=0.4, covered=1, base_error_px=0)


def test_disjoint_boxes_and_subpixel_bases():
    result = compare_box((0, 0, 10, 8), (10, 1, 16, 8.5))
    assert result == dict(iou=0, covered=0, base_error_px=0.5)


def test_withdrawing_match_preserves_both_denominators():
    rows = sensitivity(dict(tp=2, fp=1, fn=2), 1)
    assert rows[1]["precision"] == pytest.approx(1 / 3)
    assert rows[1]["recall"] == 0.25
    with pytest.raises(ValueError):
        sensitivity(dict(tp=0, fp=0, fn=0), 1)


def test_progress_uses_elapsed_differences_and_keeps_tail():
    samples = [
        dict(frames=n, seconds=t, peak_mib=300)
        for n, t in [(1, 2), (101, 42), (201, 82), (229, 96)]
    ]
    rows = intervals(samples)
    assert [(r["start"], r["end"]) for r in rows] == [(0, 101), (101, 201), (201, 229)]
    assert [r["fps"] for r in rows] == pytest.approx([101 / 42, 2.5, 2])
    assert intervals([]) == []
