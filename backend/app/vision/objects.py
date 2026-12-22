"""Optional COCO knife observations. No track or ownership association."""

from hashlib import sha256
from functools import lru_cache
import cv2
from ..core.settings import ROOT
from ..rules.engine import Observation

MODEL_SHA = "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"
SAMPLE = ROOT / "datasets/santoku.jpg"
SAMPLE_SHA = "74e9e0056691901f53b5b6675394d54880f555ef316925d5d94f7f47fe2a176f"
KNIFE = 43
THRESHOLD = 0.30


@lru_cache(maxsize=8)
def _digest(path, mtime, size):
    return sha256(path.read_bytes()).hexdigest()


def verified(path, digest):
    try:
        stat = path.stat()
        return _digest(path, stat.st_mtime_ns, stat.st_size) == digest
    except OSError:
        return False


class KnifeReview:
    """Group continuous frame-level candidates into one pending review."""

    def __init__(self):
        self.last = None

    def update(self, t, boxes, image):
        if not boxes:
            return []
        for box in boxes:
            x, y, r, b = box.xyxy
            cv2.rectangle(image, (x, y), (r, b), (50, 190, 255), 2)
            cv2.putText(
                image,
                f"Knife? {box.score:.0%}",
                (x, max(18, y - 6)),
                0,
                0.6,
                (50, 190, 255),
                2,
            )
        previous = self.last
        self.last = t
        if previous is not None and t - previous <= 2:
            return []
        score = max(b.score for b in boxes)
        return [
            Observation(
                None,
                "Frame",
                "knife candidate",
                t,
                f"Experimental COCO knife class, model score {score:.2f} (threshold {THRESHOLD:.2f}). Inspect the highlighted object. Kitchen utensils can match. No person, ownership or intent is inferred.",
            )
        ]
