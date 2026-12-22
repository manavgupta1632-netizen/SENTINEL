from dataclasses import dataclass
from typing import Protocol
from .geometry import Geometry


@dataclass
class Observation:
    track: int | None
    zone: str
    kind: str
    time: float
    explanation: str


class Rule(Protocol):
    def update(
        self, track: int, t: float, p: tuple[float, float]
    ) -> list[Observation]: ...


class Dedup:
    def __init__(self):
        self.recent = {}

    def accept(self, e):
        key = e.track, e.zone, e.kind
        if e.time - self.recent.get(key, -10) < 0.6:
            return False
        self.recent[key] = e.time
        return True


@dataclass
class Visit:
    t: float
    point: tuple
    side: bool
    start: float
    reported: bool = False
    pending_since: float | None = None


class Spatial:
    def __init__(self, zones, movement=False):
        from .patterns import Patterns

        self.patterns = Patterns() if movement else None
        self.regions = [(z, Geometry(z)) for z in zones]
        self.states = {}
        self.dedup = Dedup()

    def expire(self, t):
        self.states = {k: v for k, v in self.states.items() if t - v.t <= 1}
        if self.patterns:
            self.patterns.expire(self.states)
        self.dedup.recent = {k: v for k, v in self.dedup.recent.items() if t - v <= 1}

    def update(self, track, t, p):
        events = []
        self.expire(t)
        for z, g in self.regions:
            key = track, z.name
            old = self.states.get(key)
            side = g.side(p)
            if side is None:
                continue
            start = t
            if old:
                if old.side == side:
                    old.pending_since = None
                elif z.kind == "zone":
                    # Require a second observation near the edge. A decisive
                    # crossing still takes effect immediately, even at low FPS.
                    if old.pending_since is None:
                        old.pending_since = t
                    if g.edge_distance(p) < 0.015 and t - old.pending_since < 0.12:
                        continue
                    start = old.pending_since
            v = Visit(t, p, side, start)
            if side and not g.line and old and old.side:
                v.start, v.reported = old.start, old.reported
                if not v.reported and t - v.start + 1e-8 >= z.dwell:
                    v.reported = True
                    events.append(
                        Observation(
                            track,
                            z.name,
                            "presence",
                            t,
                            f"Track {track} remained in {z.name} for {t - v.start:.2f} video seconds (threshold {z.dwell:g} s).",
                        )
                    )
            self.states[key] = v
            if old and old.side != side:
                if g.line and not g.crosses(old.point, p):
                    continue
                kind = "crossing" if g.line else ("entry" if side else "exit")
                if z.kind == "fence":
                    kind = "fence " + kind
                e = Observation(
                    track,
                    z.name,
                    kind,
                    t,
                    f"Track {track} • {kind} at {z.name}. Box base moved from {old.point[0]:.2f}, {old.point[1]:.2f} to {p[0]:.2f}, {p[1]:.2f}.",
                )
                if g.line:
                    dx, dy = p[0] - old.point[0], p[1] - old.point[1]
                    direction = (
                        ("right" if dx > 0 else "left")
                        if abs(dx) > abs(dy)
                        else ("down" if dy > 0 else "up")
                    )
                    e.explanation += f" Movement across the line was mainly {direction} in the image."
                if z.kind == "fence":
                    e.explanation += (
                        " This records simulated fence-region occupancy only."
                    )
                if z.kind == "fence" or self.dedup.accept(e):
                    events.append(e)
        if self.patterns:
            self.patterns.update(track, t, p, self, events)
        return events
