from scripts.fresh_labels13 import replay
from scripts.followup13 import transitions
from scripts.residuals13 import evidence_check


def test_native_entry_requires_consecutive_frames():
    left = {1: (0, 0, 10, 30)}
    center = {1: (40, 0, 60, 30)}
    assert not replay([left, {}, center], 100, 100)["native"]
    report = replay([left] + [center] * 5, 100, 100)
    assert report["native"] == [(1, 1, "entry")]
    assert report["original"] == report["guard"] == [(1, 5, "entry")]


def test_transitions_need_same_label_direction_and_time():
    refs = [(1, 20, "entry")]
    trace = dict(pairs={20: {1: 5}}, transitions=[(5, 20, "entry"), (5, 20, "entry")])
    m = transitions(refs, trace)
    assert (m["tp"], m["fp"]) == (1, 1)
    for label, frame, kind in [(2, 20, "entry"), (1, 33, "entry"), (1, 20, "exit")]:
        assert transitions([(label, frame, kind)], trace)["tp"] == 0
    trace["pairs"][20] = {}
    assert transitions(refs, trace)["tp"] == 0


def test_unsupported_time_match_is_retained_for_review():
    event = dict(
        matched=0, observations=4, status="matched", zone="A", kind="entry", time=1
    )
    flagged = evidence_check({"test": [event, dict(event, matched=1)]})
    assert len(flagged) == 1 and flagged[0]["status"] == "matched"
