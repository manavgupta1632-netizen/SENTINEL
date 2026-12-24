from collections import deque
from typing import Protocol
from trackers import ByteTrackTracker
import supervision as sv
import numpy as np
from .detection import Box
from .focus import overlap


class Tracker(Protocol):
    def update(
        self, boxes: list[Box], w: int, h: int, timestamp: float | None = None
    ) -> list[Box]: ...


class Trails:
    def __init__(self, limit=48):
        self.paths = {}
        self.limit = limit

    def push(self, box, w, h, t):
        self.paths.setdefault(box.id, deque(maxlen=self.limit)).append(
            (t, *box.foot(w, h))
        )

    def pixels(self, w, h, t):
        self.paths = {k: p for k, p in self.paths.items() if t - p[-1][0] <= 1.5}
        return {k: [(x * w, y * h) for _, x, y in p] for k, p in self.paths.items()}


class ByteTracker:
    def __init__(
        self, confidence=0.45, *, buffer=15, overlap=0.1, timing=False, prior_window=0.1
    ):
        if not 0 < prior_window <= 0.2:
            raise ValueError("Confirmation window must be within 0.2 seconds")
        self.prior_window = prior_window
        self.confidence = confidence
        self.timing = timing
        self.starts = {}
        self.pending = []
        self.seen = {}
        self.last = None
        self.shape = None
        self.engine = ByteTrackTracker(
            track_activation_threshold=confidence,
            high_conf_det_threshold=confidence,
            minimum_consecutive_frames=1,
            minimum_iou_threshold=overlap,
            lost_track_buffer=buffer,
        )

    def update(self, boxes, w, h, timestamp=None):
        scale = np.array([w, h, w, h]) / 1000
        d = sv.Detections(
            xyxy=np.array([b.xyxy for b in boxes], float).reshape(-1, 4) / scale,
            confidence=np.array(
                [
                    max(self.confidence, b.score) if b.adaptive else b.score
                    for b in boxes
                ]
            ),
            data={"raw_score": np.array([b.score for b in boxes])},
            class_id=np.zeros(len(boxes), int),
        )
        r = self.engine.update(d, timestamp=timestamp)
        linked = [
            Box(tuple(map(int, np.round(coords * scale))), float(score), int(i))
            for coords, score, i in zip(
                r.xyxy, r.data.get("raw_score", r.confidence), r.tracker_id
            )
            if i >= 0
        ]
        if self.timing and timestamp is not None:
            self.confirm_starts(boxes, linked, w, h, timestamp)
        return linked

    def confirm_starts(self, boxes, linked, w, h, t):
        """Keep one unassigned observation only for an unambiguous confirmation."""
        self.starts = {}
        if t == self.last and self.shape == (w, h):
            return
        if (
            self.shape != (w, h)
            or self.last is None
            or not 0 < t - self.last <= self.prior_window + 1e-8
        ):
            self.pending = []
        if self.pending:
            matches = [
                [j for j, a in enumerate(self.pending) if overlap(a, b) >= 0.65]
                for b in linked
            ]
            for b, ids in zip(linked, matches):
                if (
                    b.id not in self.seen
                    and len(ids) == 1
                    and sum(ids[0] in row for row in matches) == 1
                ):
                    self.starts[b.id] = (self.last, self.pending[ids[0]].foot(w, h))
        self.seen = {k: v for k, v in self.seen.items() if 0 <= t - v <= 1}
        self.seen.update({b.id: t for b in linked})
        assigned = {b.xyxy for b in linked}
        self.pending = [
            b for b in boxes if b.score >= self.confidence and b.xyxy not in assigned
        ]
        self.last, self.shape = t, (w, h)
