import pytest

from scripts.visit_review13 import REVIEW, summarize


def test_credit_and_support_are_separate():
    rows = [
        {
            "scene": s,
            "label": k,
            "height": 39,
            "status": "matched",
            "tracks": {},
            "tracked": 0,
            "frames": 5,
        }
        for s, k in REVIEW
    ]
    rows[0].update(height=40, tracks={"0": 4}, tracked=4, status="missed")
    report = summarize(rows)
    assert report["40 px or more"]["supported"] == 1
    assert report["40 px or more"]["credited"] == 0
    assert report["under 40 px"]["supported"] == 0
    assert report["under 40 px"]["credited"] == 12
    with pytest.raises(ValueError, match="Incomplete"):
        summarize(rows[:-1])
    with pytest.raises(ValueError, match="Unexpected"):
        summarize(rows + [rows[0]])
