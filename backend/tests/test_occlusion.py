from backend.app.vision.detection import Box
from backend.app.vision.focus import Focus, TrackFusion
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
from scripts.occlusion13 import extra_reason
from scripts.mot_long13 import assess

WEAK = Box((30, 20, 38, 33), 0.25)
CROP = Box((5, 20, 13, 33), 0.79)


def test_corroboration_requires_fresh_unambiguous_detection():
    f = Focus((0.25, 0, 0.75, 0.8), 0.45, False)
    f.merge([WEAK], [CROP], 100, 100, 0)
    assert f.merge([], [], 100, 100, 0.03) == []
    assert f.merge([WEAK, WEAK], [], 100, 100, 0.06) == [WEAK, WEAK]
    b = f.merge([WEAK], [], 100, 100, 0.1)[0]
    assert b.corroborated and b.score == WEAK.score and b.xyxy == WEAK.xyxy
    assert not b.adaptive
    fusion = TrackFusion(21)
    assert fusion.primary([WEAK], [b], 100, 100, 0.1, sampled=False) == [WEAK]
    assert f.merge([WEAK], [], 100, 100, 0.2) == [WEAK]
    f.merge([WEAK], [CROP], 100, 100, 0.4)
    assert f.merge([WEAK], [], 200, 100, 0.43) == [WEAK]


def test_history_needs_two_crop_checks_and_never_counts_repeated_time():
    from backend.app.vision.tracking import ByteTracker

    raw = Box(WEAK.xyxy, 0.34)
    high = Box(WEAK.xyxy, 0.7)
    for repeat in (True, False):
        fusion = TrackFusion(21)
        tracker = ByteTracker()
        for i in range(13):
            sample = i in (6, 12)
            fusion.track(
                tracker,
                [raw],
                [high if sample else raw],
                100,
                100,
                0 if repeat and i < 6 else i / 30,
                sampled=sample,
            )
            if i < 12:
                assert not fusion.confirmed
        assert fusion.confirmed == int(not repeat)


def test_zone_margin_rejects_jitter_exact_edge_and_sparse_positions():
    z = Zone(
        name="Center",
        kind="zone",
        points=[(0.3, 0), (0.7, 0), (0.7, 1), (0.3, 1)],
        dwell=0.5,
    )
    e = Spatial([z], edge_support=True, min_coverage=0.8)
    events = []
    for i in range(31):
        t = i / 30
        events.extend(e.update(1, t, (0.301, 0.5)))
        assert not e.update(2, t, (0.3, 0.5))
        assert not e.update(3, t, (0.299 if i % 2 else 0.301, 0.5))
        if i % 6 == 0:
            assert not e.update(4, t, (0.301, 0.5))
    assert [(x.track, x.kind, x.time) for x in events] == [(1, "presence", 0.6)]
    e.expire(2)
    assert not e.inside_since


def test_simultaneous_extras_keep_distinct_ids():
    pairs = {f: {1: 10, 2: 20} for f in range(61)}
    trace = {}
    assess([(1, 60)], [(10, 60), (20, 60)], pairs, trace=trace)
    assert trace["extras"] == [(20, 60)]
    assert extra_reason(20, 60, pairs, [(2, 80)])["reason"] == "outside timing window"
    assert extra_reason(20, 60, pairs, [])["reason"] == "no qualifying visit"
