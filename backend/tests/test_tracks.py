from backend.app.vision.tracking import ByteTracker, Box, Trails
from backend.app.vision.detection import draw
import numpy as np


def test_people():
    def step(tracker, k=1):
        return tracker.update(
            [
                Box((10 * k, 0, 30 * k, 60 * k), 0.9),
                Box((50 * k, 10, 70 * k, 90 * k), 0.9),
            ],
            100 * k,
            100 * k,
        )

    a = ByteTracker()
    b = ByteTracker()
    trails = Trails(4)
    for t in range(8):
        people = step(a)
        for p in people:
            trails.push(p, 100, 100, t / 10)
    ids = {p.id for p in people}
    assert len(ids) == 2 and not b.engine.tracks
    assert all(len(p) == 4 for p in trails.paths.values())
    assert draw(
        np.zeros((100, 100, 3), np.uint8), people, trails.pixels(100, 100, 1)
    ).any()
    a.update([], 100, 100)
    assert {p.id for p in step(a, 2)} == ids
    for _ in range(35):
        a.update([], 100, 100)
    assert not trails.pixels(100, 100, 4)
    step(a)
    assert ids.isdisjoint(p.id for p in step(a))


def test_weak_matches_do_not_create_new_tracks():
    a = ByteTracker(0.45)
    weak = Box((10, 10, 50, 90), 0.25)
    strong = Box(weak.xyxy, 0.8)
    assert not a.update([weak], 100, 100)
    assert not a.engine.tracks
    a.update([strong], 100, 100)
    original = a.update([strong], 100, 100)[0]
    linked = a.update([weak, Box((70, 10, 90, 90), 0.25)], 100, 100)
    assert [b.id for b in linked] == [original.id]
