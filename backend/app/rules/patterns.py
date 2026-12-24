"""Session-local pattern observations for restricted polygons only."""

from dataclasses import dataclass, field
from collections import deque
from math import dist
from .engine import Observation
from .movement import Reversal


@dataclass
class PatternState:
    first_entry: float | None = None
    last_turn: float | None = None
    anchor: tuple | None = None
    since: float = 0
    stationary: bool = False
    path: deque = field(default_factory=lambda: deque(maxlen=120))
    turns: Reversal = field(default_factory=Reversal)


class Patterns:
    """Consume stable sides from Spatial, so all rules share its gap and edge policy."""

    def __init__(self):
        self.states = {}

    def expire(self, visits):
        self.states = {key: s for key, s in self.states.items() if key in visits}

    def update(self, track, t, p, spatial, events):
        for zone, _ in spatial.regions:
            key = (track, zone.name)
            visit = spatial.states.get(key)
            if zone.kind != "zone" or not visit or visit.t != t:
                continue
            state = self.states.setdefault(key, PatternState())
            if not visit.side:
                state.path.clear()
                state.anchor = None
                state.last_turn = None
                if state.turns.last:
                    state.turns = Reversal()
                continue

            def emit(kind, reason):
                events.append(
                    Observation(
                        track,
                        zone.name,
                        kind,
                        t,
                        f"Track {track} in {zone.name}: {reason}",
                    )
                )

            if any(e.zone == zone.name and e.kind == "entry" for e in events):
                if state.first_entry is not None and 1 <= t - state.first_entry <= 30:
                    emit(
                        "repeat visit",
                        f"two observed entries {t - state.first_entry:.1f} s apart, with an exit between them.",
                    )
                    state.first_entry = None
                else:
                    state.first_entry = t
            if state.anchor is None or dist(state.anchor, p) > 0.02:
                state.anchor = p
                state.since = t
                state.stationary = False
            elif not state.stationary and t - state.since >= 3:
                state.stationary = True
                emit(
                    "stationary",
                    f"box base stayed within 0.02 normalized units of its starting point for {t - state.since:.1f} s.",
                )
            state.path.append((t, *p))
            if state.turns.evaluate(track, state.path):
                if state.last_turn is not None and t - state.last_turn <= 15:
                    emit(
                        "repeated turns",
                        f"two direction changes over 143 degrees, {t - state.last_turn:.1f} s apart during this visit.",
                    )
                    state.last_turn = None
                else:
                    state.last_turn = t
