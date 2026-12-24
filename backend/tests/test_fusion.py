"""Late fusion protects primary IDs and exposes tentative boxes separately."""

from dataclasses import replace

import numpy as np
import pytest

from backend.app.vision.detection import Box, draw
from backend.app.vision.focus import TrackFusion
from backend.app.vision.tracking import ByteTracker

BASE = Box((10, 20, 30, 50), 0.37)
CROP = Box((11, 20, 31, 50), 0.84)
TRACK = replace(BASE, id=7)


def test_duplicate_does_not_displace_active_track_or_start_another():
    fusion = TrackFusion(21)
    assert fusion.update([BASE], [CROP], [TRACK], 100, 100, 0) == [TRACK]
    assert not fusion.preview
    assert fusion.update([], [CROP, BASE], [], 100, 100, 0.2) == [replace(CROP, id=7)]
    assert fusion.recovered == 1
    assert not fusion.update([], [CROP], [], 100, 100, 0.2)
    assert not fusion.update([], [CROP], [], 100, 100, 0.41)
    assert fusion.preview == [CROP]


def test_ambiguous_recovery_and_resizing_remain_unassigned():
    fusion = TrackFusion(21)
    other = Box((15, 20, 35, 50), 0.8, 9)
    fusion.update([], [], [TRACK, other], 100, 100, 0)
    assert not fusion.update([], [CROP], [], 100, 100, 0.1)
    assert fusion.preview == [CROP]
    assert not fusion.update([], [CROP], [], 200, 100, 0.2)
    assert not fusion.recent
    assert draw(np.zeros((100, 200, 3), np.uint8), [], candidates=fusion.preview).any()


@pytest.mark.parametrize("interval,required", [(0.2, 2), (1 / 30, 3)])
def test_persistent_agreement_preserves_original_coordinates_and_score(
    interval, required
):
    fusion = TrackFusion(21)
    for i in range(round(0.4 / interval) + 1):
        t = i * interval
        sampled = i % round(0.2 / interval) == 0
        proposal = CROP if sampled else BASE
        row = fusion.primary([BASE], [proposal], 100, 100, t, sampled=sampled)
        assert row[0].xyxy == BASE.xyxy and row[0].score == BASE.score
        assert row[0].adaptive == (sampled and round(t / 0.2) + 1 >= required)
        fusion.update([BASE], [proposal], [], 100, 100, t)
    assert fusion.primary([BASE], [CROP], 100, 100, 1.1, sampled=True) == [BASE]


def test_preview_only_cannot_seed_or_extend_a_track():
    fusion = TrackFusion(21)
    tracker = ByteTracker(buffer=21)
    for i in range(12):
        assert not fusion.track(tracker, [], [CROP], 100, 100, i / 5, sampled=True)
    strong = replace(BASE, score=0.9)
    for i in range(12, 16):
        linked = fusion.track(
            tracker, [strong], [strong], 100, 100, i / 5, sampled=True
        )
    assert len(linked) == 1
    old = linked[0].id
    assert fusion.track(tracker, [], [CROP], 100, 100, 3.2, sampled=True)[0].id == old
    assert (
        fusion.track(tracker, [strong], [strong], 100, 100, 3.4, sampled=True)[0].id
        == old
    )
    assert fusion.primary(
        [BASE], [replace(BASE, adaptive=True)], 100, 100, 3.5, sampled=False
    ) == [BASE]
