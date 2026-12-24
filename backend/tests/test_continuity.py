from backend.app.core.settings import defaults
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
from backend.app.vision.tracking import ByteTracker, Box
from backend.app.rules.geometry import Geometry
from scripts.misses13 import reason
from scripts.mot_long13 import pair_boxes


def test_clipped_feet_count_toward_presence_without_corner_jitter():
    zone = Zone(
        name="Bottom",
        kind="zone",
        dwell=1,
        points=[(0.3, 0), (0.7, 0), (0.7, 1), (0.3, 1)],
    )
    engine = Spatial([zone], min_coverage=0.8)
    events = []
    for frame in range(11):
        events.extend(engine.update(2, frame / 10, (0.5, 1 - (frame % 2) / 540)))
    assert [e.kind for e in events] == ["presence"]
    assert "11/11" in events[0].explanation
    g = Geometry(zone)
    assert g.side((0.301, 1)) is None
    assert g.side((0.2, 1)) is False
    assert Geometry(zone.model_copy(update={"kind": "fence"})).side((0.5, 1)) is None
    assert rule().regions[0][1].side((0.5, 0.799)) is None


def test_frame_border_does_not_fill_concave_zone():
    zone = Zone(
        name="Split",
        kind="zone",
        points=[
            (0, 0),
            (1, 0),
            (1, 1),
            (0.6, 1),
            (0.6, 0.5),
            (0.4, 0.5),
            (0.4, 1),
            (0, 1),
        ],
    )
    g = Geometry(zone)
    assert g.side((0.2, 1)) and g.side((0.8, 1))
    assert g.side((0.5, 1)) is False


def test_miss_categories_and_one_to_one_overlap():
    labels = {1: (0, 0, 2, 2), 2: (0, 0, 2, 2)}
    assert len(pair_boxes(labels, [Box((0, 0, 1, 2), 0.7, 4)])) == 1
    row = dict(samples=61, supported=40, best_track_samples=31, matched=False)
    assert reason(30, row, []) == "insufficient detector overlap"
    assert reason(31, row, [16]) == "alert outside tolerance"
    assert reason(31, row, []) == "no dwell alert on qualifying ID"
    assert reason(40, dict(row, best_track_samples=30), []) == "split IDs"
    assert reason(40, dict(row, supported=25), []) == "insufficient tracked overlap"


def rule():
    zone = Zone(
        name="Lab",
        kind="zone",
        points=[(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)],
        dwell=1,
    )
    return Spatial([zone], min_coverage=defaults().dwell_coverage)


def test_sparse_visit_and_recovery():
    engine = rule()
    events = []
    for frame in range(26):
        t = frame / 10
        engine.expire(t)
        # Multiple tracks and repeated timestamps must not advance the frame count.
        engine.update(2, t, (0.1, 0.5))
        if frame not in (1, 2, 3, 4):
            events.extend(engine.update(1, t, (0.5, 0.5)))
            events.extend(engine.update(1, t, (0.5, 0.5)))
    assert [(e.kind, e.time) for e in events] == [("presence", 1.9)]
    assert "16/20" in events[0].explanation


def test_brief_occlusion_preserves_time_and_long_gap_resets():
    engine = rule()
    events = []
    for i in range(11):
        engine.expire(i / 10)
        if i not in (5, 6):
            events.extend(engine.update(7, i / 10, (0.5, 0.5)))
    assert len(events) == 1 and "9/11" in events[0].explanation
    assert not engine.update(7, 2.2, (0.5, 0.5))
    assert not engine.update(7, 2.7, (0.5, 0.5))
    assert [e.kind for e in engine.update(7, 3.2, (0.5, 0.5))] == ["presence"]


def test_weak_low_overlap_box_cannot_take_track():
    tracker = ByteTracker(overlap=defaults().track_overlap)
    original = Box((10, 10, 60, 90), 0.9)
    for i in range(3):
        linked = tracker.update([original], 100, 100, i / 30)
    prior = linked[0].id
    # 11 pixels of intersection over 89 pixels of union.
    assert not tracker.update([Box((49, 10, 99, 90), 0.2)], 100, 100, 3 / 30)
    assert tracker.update([original], 100, 100, 4 / 30)[0].id == prior


def test_short_gap_recovers_id_without_inventing_boxes_and_long_gap_expires():
    tracker = ByteTracker(buffer=defaults().track_buffer, overlap=defaults().track_overlap)
    box = Box((20, 10, 45, 80), 0.9)
    for i in range(4):
        linked = tracker.update([box], 100, 100, i / 10)
    prior = linked[0].id
    for i in range(4, 9):
        assert not tracker.update([], 100, 100, i / 10)
    assert tracker.update([box], 100, 100, 0.9)[0].id == prior
    for i in range(10, 19):
        assert not tracker.update([], 100, 100, i / 10)
    for i in range(19, 22):
        linked = tracker.update([box], 100, 100, i / 10)
    assert linked[0].id != prior
