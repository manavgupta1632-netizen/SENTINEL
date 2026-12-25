import pytest

from scripts.mot15_tracks import replay, summarize


def test_switch_after_gap_but_not_after_missing_annotation():
    result = summarize(
        [
            (0, True, True, True, 0),
            (1, True, False, True, None),
            (2, True, False, False, None),
            (3, False, True, True, 3),
            (5, False, True, True, 2),
        ]
    )
    assert result == {
        "n": 5,
        "tracked": 3,
        "switches": 1,
        "after_gap": 1,
        "longest_unmatched": 2,
        "small": 3,
        "small_missed": 2,
        "proposal_only": 1,
        "small_tracked": 1,
    }


def test_replay_guard():
    base = {"matched_total": {"under40": [0, 1]}, "sampled": 1}
    with pytest.raises(ValueError, match="Incomplete"):
        replay([], base)
    with pytest.raises(ValueError, match="Timestamp"):
        replay([[1, 200, 200, {}, []]], base)
    with pytest.raises(ValueError, match="Detection"):
        replay([[0, 200, 200, {}, []]], base)
