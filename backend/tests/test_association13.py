import pytest

from backend.app.vision.detection import Box
from backend.app.vision.tracking import ByteTracker
from backend.app.rules.engine import Spatial
from scripts.association13 import diagnose, CropFusion, ZONES


def test_confirmed_initial_sample_at_five_hz():
    tracker = ByteTracker(timing=True, prior_window=0.2)
    engine = Spatial(ZONES, prior_window=0.2)
    box = Box((40, 10, 60, 60), 0.9)
    events = []
    for i in range(12):
        t = i / 5
        engine.expire(t)
        for b in tracker.update([box], 100, 100, t):
            events.extend(
                engine.update(b.id, t, b.foot(100, 100), prior=tracker.starts.get(b.id))
            )
    assert [e.time for e in events if e.kind == "presence"] == [2.0]


def test_confirmation_rejects_stale_samples():
    with pytest.raises(ValueError):
        ByteTracker(prior_window=0.21)
    with pytest.raises(ValueError):
        Spatial(ZONES, prior_window=0.21)
    tracker = ByteTracker(timing=True, prior_window=0.2)
    box = Box((40, 10, 60, 60), 0.9)
    tracker.update([box], 100, 100, 0)
    tracker.update([box], 100, 100, 0.201)
    assert not tracker.starts


def test_crop_excludes_recovery_and_duplicates():
    fusion = CropFusion(21)
    a = Box((0, 0, 10, 10), 0.9)
    b = Box((40, 10, 60, 60), 0.9, recovery_only=True)
    assert fusion.primary([a], [a, a, b], 100, 100, 0, sampled=True) == [a]


@pytest.mark.parametrize("fps,width", [(25, 586), (30, 960)])
def test_repeat_requires_continuous_label(fps, width):
    labels = [{1: (width * 0.4, 0, width * 0.6, 10)} for _ in range(fps * 5)]
    trace = dict(
        pairs={
            i: {1: 3 if i <= 2 * fps else 4} for i in range(0, len(labels), fps // 5)
        },
        predictions=[(3, 2 * fps), (4, 4 * fps)],
    )

    def audit():
        return diagnose(
            dict(visits=[dict(matched=True)]), trace, labels, [(1, 2 * fps)], fps, width
        )

    assert audit()["repeat"] == 1
    assert audit()["adjacent"] == 1
    labels[3 * fps] = {}
    assert not audit()["repeat"]
