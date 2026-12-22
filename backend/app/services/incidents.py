"""Session-local grouping. Never join observations across tracks or cameras."""

from dataclasses import dataclass


@dataclass
class Tail:
    event: int
    kind: str
    time: float


class IncidentIndex:
    def __init__(self):
        self.tails = {}

    def expire(self, states):
        # A lost visit cannot pick up its old review after an observation gap.
        self.tails = {k: v for k, v in self.tails.items() if k in states}

    def previous(self, obs):
        last = self.tails.get((obs.track, obs.zone))
        if last is None or obs.track is None or obs.kind in ("crossing", "entry"):
            return None
        if obs.kind == "fence entry":
            # Keep a brief edge oscillation in the timeline. A sustained exit
            # starts a new review on return. Never discard the raw samples.
            if last.kind != "fence exit" or not 0 <= obs.time - last.time < 0.5:
                return None
        elif last.kind in ("exit", "fence exit"):
            return None
        return last.event

    def record(self, obs, event):
        if obs.track is not None and obs.kind != "crossing":
            self.tails[obs.track, obs.zone] = Tail(event, obs.kind, obs.time)
