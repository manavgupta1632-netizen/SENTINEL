from dataclasses import replace

from backend.app.vision.detection import Box
from backend.app.vision.tracking import ByteTracker
from backend.app.vision.focus import Focus, TrackFusion
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone


def test_occluded_motion_needs_fresh_box_and_cannot_chain():
    fusion = TrackFusion(21, occlusion=True)
    a = Box((10, 10, 30, 40), 0.9, 7)
    b = Box((18, 10, 38, 40), 0.85, 7)
    weak = Box((26, 10, 46, 40), 0.32)
    fusion.update([], [], [a], 100, 100, 0)
    fusion.update([], [], [b], 100, 100, 0.1)
    assert not fusion.update([], [], [], 100, 100, 0.15)
    assert fusion.update([weak], [weak], [], 100, 100, 0.2) == [replace(weak, id=7)]
    assert not fusion.update([weak], [weak], [], 100, 100, 0.55)


def test_recovery_crop_never_seeds_or_previews_a_stray_track():
    focus = Focus((0, 0, 1, 1), 0.45, False, occlusion=True)
    fusion = TrackFusion(21, occlusion=True)
    crop = Box((10, 10, 25, 30), 0.34)
    boxes = focus.merge([], [crop], 100, 100, 0)
    assert len(boxes) == 1 and boxes[0].recovery_only
    assert not fusion.update([], boxes, [], 100, 100, 0)
    assert not fusion.preview
    fusion.update([], [], [replace(crop, id=8)], 100, 100, 0.1)
    assert fusion.update([], boxes, [], 100, 100, 0.2)[0].id == 8


def test_scale_learning_is_local_and_needs_fresh_support():
    focus = Focus((0, 0, 1, 1), 0.45, False, perspective=True)
    high = Box((10, 10, 16, 22), 0.9)
    weak = Box((10, 10, 16, 22), 0.31)
    other = Box((10, 70, 16, 82), 0.31)
    for i in range(15):
        result = focus.merge([high] if i < 12 else [weak, other], [], 100, 100, i / 30)
    assert result[0].corroborated and result[0].score == 0.31
    assert not result[1].corroborated
    assert not focus.merge([weak], [], 200, 200, 0.6)[0].corroborated
    assert not focus.merge([], [], 200, 200, 0.7)


def test_start_correction_uses_real_pts_and_excludes_outside_positions():
    zone = Zone(
        name="Center",
        kind="zone",
        points=[(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)],
        dwell=0.5,
    )
    engine = Spatial([zone], min_coverage=0.8)
    engine.expire(0)
    events = []
    for i in range(1, 7):
        for k, x in [(1, 0.5), (2, 0.15)]:
            events.extend(
                engine.update(
                    k, i / 10, (0.5, 0.5), prior=(0, (x, 0.5)) if i == 1 else None
                )
            )
    assert [(e.track, e.time) for e in events] == [(1, 0.5), (2, 0.6)]
    assert "6/6" in events[0].explanation
    short = Spatial([zone.model_copy(update={"dwell": 0.1})])
    short.expire(0)
    assert short.update(1, 0.1, (0.5, 0.5), prior=(0, (0.5, 0.5)))[0].time == 0.1


def test_one_to_one_confirmation_excludes_stale_ambiguous_and_existing_ids():
    raw = Box((10, 10, 40, 60), 0.8)
    linked = replace(raw, id=9)
    for first, delay in [
        ([raw, raw], 0.05),
        ([raw], 0.2),
        ([replace(raw, score=0.3)], 0.05),
    ]:
        tracker = ByteTracker(timing=True)
        tracker.confirm_starts(first, [], 100, 100, 0)
        tracker.confirm_starts([raw], [linked], 100, 100, delay)
        assert not tracker.starts
    tracker = ByteTracker(timing=True)
    tracker.confirm_starts([raw], [], 100, 100, 0)
    tracker.confirm_starts([raw], [linked], 100, 100, 0.05)
    assert tracker.starts == {9: (0, (0.25, 0.6))}
    tracker.confirm_starts([raw], [], 100, 100, 0.1)
    tracker.confirm_starts([raw], [linked], 100, 100, 0.15)
    assert not tracker.starts
