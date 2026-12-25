import pytest

from scripts.visit_compare13 import check_cache, coverage


def test_alignment():
    record = {"model": "a", "frames": [[0, []], [0.04, []]]}
    check_cache(record, "a")
    with pytest.raises(ValueError, match="Checkpoint"):
        check_cache(record, "b")
    record["frames"][1][0] = 0.08
    with pytest.raises(ValueError, match="timing"):
        check_cache(record, "a")


def test_coverage_does_not_merge_ids():
    visits = [
        {
            "frames": 5,
            "raw": 5,
            "strong": 4,
            "tracked": sum(ids.values()),
            "tracks": ids,
        }
        for ids in ({0: 4}, {1: 2, 2: 2}, {})
    ]
    assert coverage(visits) == {
        "frames": 15,
        "raw": 15,
        "strong": 12,
        "tracked": 8,
        "visits_with_tracks": 2,
        "single_id_80pct": 1,
    }
