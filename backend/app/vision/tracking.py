from collections import deque
from typing import Protocol
from trackers import ByteTrackTracker
import supervision as sv
import numpy as np
from .detection import Box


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
    def __init__(self, confidence=0.45):
        self.engine = ByteTrackTracker(
            track_activation_threshold=confidence,
            high_conf_det_threshold=confidence,
            minimum_consecutive_frames=1,
            lost_track_buffer=15,
        )

    def update(self, boxes, w, h, timestamp=None):
        scale = np.array([w, h, w, h]) / 1000
        d = sv.Detections(
            xyxy=np.array([b.xyxy for b in boxes], float).reshape(-1, 4) / scale,
            confidence=np.array([b.score for b in boxes]),
            class_id=np.zeros(len(boxes), int),
        )
        r = self.engine.update(d, timestamp=timestamp)
        return [
            Box(tuple(map(int, np.round(coords * scale))), float(score), int(i))
            for coords, score, i in zip(r.xyxy, r.confidence, r.tracker_id)
            if i >= 0
        ]
