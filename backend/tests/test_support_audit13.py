import pytest

from scripts.support_audit13 import audit


def test_support_window_and_simultaneous_events():
    row = {
        "scene": "s",
        "zone": "z",
        "kind": "presence",
        "actual": 2,
        "status": "matched",
    }
    first = {
        "zone": "z",
        "kind": "presence",
        "time": 2,
        "status": "matched",
        "track": 1,
        "observations": 1,
        "matched": 0,
        "history": [{"label": 2}, {"label": None}],
    }
    second = dict(first, track=2, matched=1, history=[{"label": 0}])
    records = [row, row, dict(row, actual=None, status="missed")]
    result = audit(records, {"s": [first, second]})
    assert [f["track"] for f in result["review"]] == [1]
    scores = result["scores"]["presence"]
    assert scores["original"]["tp"] == 2
    assert scores["without_unlinked"] == {
        "tp": 1,
        "fp": 1,
        "fn": 2,
        "precision": 0.5,
        "recall": 0.33333,
        "f1": 0.4,
    }
    with pytest.raises(ValueError, match="differ"):
        audit(records, {"s": [first]})
    with pytest.raises(ValueError, match="association"):
        audit(records, {"s": [first, dict(second, matched=0)]})
    with pytest.raises(ValueError, match="window"):
        audit(records, {"s": [first, dict(second, observations=0)]})
