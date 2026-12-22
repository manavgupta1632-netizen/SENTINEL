from .engine import Observation
from math import hypot


class Reversal:
    """Observe two opposed displacements in a recent track segment."""

    def __init__(self):
        self.last = {}

    def evaluate(self, track, path):
        t, x, y = path[-1]
        self.last = {k: v for k, v in self.last.items() if t - v < 3}
        if track in self.last:
            return []
        recent = [row for row in path if t - row[0] <= 1.5]
        if len(recent) < 5 or any(
            b[0] - a[0] > 0.5 for a, b in zip(recent, recent[1:])
        ):
            return []
        t0, a, b = recent[0]
        for tm, c, d in recent[2:-2]:
            if min(tm - t0, t - tm) < 0.2:
                continue
            l, r = hypot(c - a, d - b), hypot(x - c, y - d)
            if (
                min(l, r) >= 0.08
                and ((c - a) * (x - c) + (d - b) * (y - d)) / (l * r) < -0.8
            ):
                self.last[track] = t
                return [
                    Observation(
                        track,
                        "Frame",
                        "direction reversal",
                        t,
                        f"Track {track} changed direction by over 143 degrees in {t - t0:.2f} s. Normalized displacements {l:.2f} and {r:.2f}.",
                    )
                ]
        return []
