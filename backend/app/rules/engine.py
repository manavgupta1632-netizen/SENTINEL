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
    first_frame: int = 0
    samples: int = 1
    width: float | None = None

    def ambiguous_resize(self, point, width):
        """A center shift caused by one moving box edge is weak crossing evidence."""
        if not self.width or not width:
            return False
        change = abs(width - self.width)
        dx = abs(point[0] - self.point[0])
        dy = abs(point[1] - self.point[1])
        return (
            change >= 0.3 * max(width, self.width)
            and abs(dx - change / 2) <= 0.1 * max(width, self.width)
            and dy < dx
        )


class Spatial:
    def __init__(
        self,
        zones,
        movement=False,
        *,
        min_coverage=0.0,
        frame_edge=True,
        edge_support=False,
        prior_window=0.1,
    ):
        from .patterns import Patterns

        self.patterns = Patterns() if movement else None
        if not 0 < prior_window <= 0.2:
            raise ValueError("Confirmation window must be within 0.2 seconds")
        self.prior_window = prior_window
        self.regions = [(z, Geometry(z, frame_edge=frame_edge)) for z in zones]
        self.states = {}
        self.dedup = Dedup()
        self.expired_at = None
        self.frame = 0
        self.min_coverage = min_coverage
        self.edge_support = edge_support
        self.inside_since = {}

    def expire(self, t):
        if self.expired_at == t:
            return
        self.expired_at = t
        self.frame += 1
        if self.inside_since:
            self.inside_since = {
                k: v
                for k, v in self.inside_since.items()
                if 0 <= t - v[1] <= 0.1 + 1e-8
            }
        self.states = {k: v for k, v in self.states.items() if t - v.t <= 1}
        if self.patterns:
            self.patterns.expire(self.states)
        self.dedup.recent = {k: v for k, v in self.dedup.recent.items() if t - v <= 1}

    def update(self, track, t, p, *, score=1.0, prior=None, width=None):
        events = []
        self.expire(t)
        for z, g in self.regions:
            key = track, z.name
            old = self.states.get(key)
            side = g.side(p)
            if self.edge_support and z.kind == "zone":
                # A few pixels of edge uncertainty can hide a distant person's
                # whole visit. Require sustained strictly interior observations.
                if side is None and g.strictly_inside(p):
                    first, last, count = self.inside_since.get(key, (t, t, 1))
                    count += int(t > last)
                    self.inside_since[key] = (first, t, count)
                    if count >= 3 and t - first >= 0.1 - 1e-8:
                        side = True
                else:
                    self.inside_since.pop(key, None)
            if side is None:
                continue
            start = t
            if old:
                if old.side == side:
                    old.pending_since = None
                elif z.kind == "zone" and old.ambiguous_resize(p, width):
                    old.pending_since = None
                    continue
                elif z.kind == "zone" or (z.kind == "fence" and score < 0.2):
                    # Require a second observation near the edge. A decisive
                    # crossing still takes effect immediately, even at low FPS.
                    if old.pending_since is None:
                        old.pending_since = t
                    if (
                        z.kind == "fence" or g.edge_distance(p) < 0.015
                    ) and t - old.pending_since + 1e-8 < 0.12:
                        continue
                    start = old.pending_since
            v = Visit(t, p, side, start, first_frame=self.frame, width=width)
            if old is None and side and z.kind == "zone" and prior is not None:
                observed, foot = prior
                if (
                    self.frame > 1
                    and 0 < t - observed <= self.prior_window + 1e-8
                    and g.side(foot) is True
                ):
                    v.start = observed
                    v.first_frame = self.frame - 1
                    v.samples = 2
            if side and not g.line and old and old.side:
                v.start, v.reported = old.start, old.reported
                v.first_frame = old.first_frame
                v.samples = old.samples + int(t > old.t)
            if v.samples >= 2:
                total = self.frame - v.first_frame + 1
                if (
                    not v.reported
                    and t - v.start + 1e-8 >= z.dwell
                    and v.samples >= self.min_coverage * total
                ):
                    v.reported = True
                    events.append(
                        Observation(
                            track,
                            z.name,
                            "presence",
                            t,
                            f"Track {track} was observed in {z.name} on {v.samples}/{total} sampled timestamps over {t - v.start:.2f} video seconds (threshold {z.dwell:g} s).",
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
