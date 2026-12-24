"""Optional session-local small-person evidence for a fixed camera."""

from collections import deque
from dataclasses import replace
from statistics import median
from .detection import Box


def bounds(region, w, h):
    return tuple(round(x * scale) for x, scale in zip(region, (w, h, w, h)))


def overlap(a, b):
    x, y, r, s = a.xyxy
    l, t, u, v = b.xyxy
    area = max(0, min(r, u) - max(x, l)) * max(0, min(s, v) - max(y, t))
    return area / max(1, (r - x) * (s - y) + (u - l) * (v - t) - area)


class Perspective:
    """Estimate local person scale by foot row on one fixed camera."""

    def __init__(self):
        self.bands = [deque(maxlen=64) for _ in range(8)]
        self.previous = []
        self.last = None
        self.shape = None

    def observe(self, people, region, confidence, w, h, t):
        if self.shape != (w, h) or (self.last is not None and t < self.last):
            for band in self.bands:
                band.clear()
            self.previous = []
            self.last = None
        if t == self.last:
            return
        if self.last is None or t - self.last > 0.25:
            self.previous = []
        self.last, self.shape = t, (w, h)
        left, top, right, bottom = bounds(region, w, h)
        current = []
        scales = [median(b) if len(b) >= 12 else None for b in self.bands]
        for i, box in enumerate(people):
            x, y, r, s = box.xyxy
            if not (left <= (x + r) / 2 < right and top <= s <= bottom):
                continue
            band = min(7, int(s * 8 / h))
            size = (s - y) / h
            if box.score >= max(0.55, confidence) and y > 0 and s < h:
                self.bands[band].append(size)
            typical = scales[band]
            if (
                not typical
                or typical > 0.25
                or not 0.55 * typical <= size <= 1.5 * typical
            ):
                continue
            if box.score < max(0.2, confidence * 0.6):
                continue
            adjacent = [
                j
                for j, (prior, _) in enumerate(self.previous)
                if overlap(box, prior) >= 0.55
            ]
            n = 1
            if len(adjacent) == 1:
                n = min(3, self.previous.pop(adjacent[0])[1] + 1)
            current.append((box, n))
            if n == 3 and box.score < confidence and not box.adaptive:
                people[i] = replace(box, corroborated=True)
        self.previous = current


class Focus:
    def __init__(
        self,
        region,
        confidence,
        adaptive,
        *,
        conservative=True,
        temporal=True,
        perspective=False,
        occlusion=False,
    ):
        self.temporal = temporal
        self.perspective = Perspective() if perspective else None
        self.occlusion = occlusion
        self.anchors = []
        self.anchor_time = None
        self.anchor_shape = None
        self.conservative = conservative
        self.region = region
        self.confidence = confidence
        self.adaptive = adaptive
        self.previous = []
        self.last = None
        self.last_crop = None
        self.shape = None

    @classmethod
    def from_config(cls, cfg):
        crop = cfg.focus_mode in ("crop", "both")
        return cls(
            cfg.focus_region,
            cfg.confidence,
            cfg.focus_mode in ("adaptive", "both"),
            perspective=crop,
            occlusion=crop,
        )

    def apply(self, detector, image, full, t):
        mode = detector.config.focus_mode
        if mode == "off":
            return full
        h, w = image.shape[:2]
        if self.shape != (h, w):
            self.previous = []
            self.last_crop = None
            self.shape = (h, w)
        crop = []
        if mode in ("both", "crop") and (
            self.last_crop is None or t - self.last_crop >= 0.2 - 1e-8
        ):
            x, y, r, s = bounds(self.region, w, h)
            if r > x and s > y:
                crop = detector.analyze(image[y:s, x:r], tracking=True)[0]
                self.last_crop = t
        return self.merge(full, crop, w, h, t)

    def merge(self, full, crop, w, h, t):
        people = self._merge(full, crop, w, h, t)
        if not self.temporal:
            return people
        if self.anchor_shape != (w, h) or (
            self.anchor_time is not None and not 0 < t - self.anchor_time < 0.2 - 1e-8
        ):
            self.anchors = []
        if crop:
            self.anchor_time, self.anchor_shape = t, (w, h)
            self.anchors = [
                b
                for i, b in enumerate(people)
                if b.score >= max(0.6, self.confidence)
                and (i >= len(full) or b != full[i])
            ]
        elif self.anchors:
            # Revalidate against a current detector box. Never copy an old box.
            matches = [
                [j for j, a in enumerate(self.anchors) if overlap(b, a) >= 0.6]
                for b in full
            ]
            for i, ids in enumerate(matches):
                b = people[i]
                if (
                    len(ids) == 1
                    and sum(ids[0] in row for row in matches) == 1
                    and max(0.1, self.confidence * 4 / 9) <= b.score < self.confidence
                    and not b.adaptive
                ):
                    people[i] = replace(b, corroborated=True)
        if self.perspective:
            self.perspective.observe(people, self.region, self.confidence, w, h, t)
        if self.occlusion and crop:
            left, top, right, bottom = bounds(self.region, w, h)
            for box in crop:
                x, y, r, s = box.xyxy
                if (
                    max(0.25, self.confidence * 0.5)
                    <= box.score
                    < max(0.65, self.confidence)
                    and (left == 0 or x > 1)
                    and (top == 0 or y > 1)
                    and (right == w or r < right - left - 1)
                    and (bottom == h or s < bottom - top - 1)
                ):
                    candidate = Box(
                        (x + left, y + top, r + left, s + top),
                        box.score,
                        recovery_only=True,
                    )
                    if not any(overlap(candidate, b) > 0.4 for b in people):
                        people.append(candidate)
        return people

    def _merge(self, full, crop, w, h, t):
        left, top, right, bottom = bounds(self.region, w, h)
        people = list(full)
        for box in crop:
            x, y, r, s = box.xyxy
            if (
                s - y > 0.22 * h
                or (left and x <= 1)
                or (top and y <= 1)
                or (right < w and r >= right - left - 1)
                or (bottom < h and s >= bottom - top - 1)
            ):
                continue
            candidate = Box((x + left, y + top, r + left, s + top), box.score)
            if self.conservative and candidate.score < self.confidence:
                continue
            duplicates = [
                i for i, other in enumerate(people) if overlap(candidate, other) >= 0.45
            ]
            if not duplicates:
                if not self.conservative or candidate.score >= max(
                    0.65, self.confidence
                ):
                    people.append(candidate)
            elif len(duplicates) == 1 and people[duplicates[0]].score < candidate.score:
                if (
                    not self.conservative
                    or people[duplicates[0]].score < self.confidence
                ):
                    people[duplicates[0]] = candidate
        if not self.adaptive:
            return people
        if self.last is not None and not 0 < t - self.last <= 0.5:
            self.previous = []
        self.last = t
        current = []
        needed = 5 if self.conservative else 3
        floor = self.confidence * (0.8 if self.conservative else 2 / 3)
        for i, b in enumerate(people):
            x, y, r, s = b.xyxy
            if not (
                left <= (x + r) / 2 < right
                and top <= s <= bottom
                and s - y <= 0.16 * h
                and b.score >= max(0.1, floor)
            ):
                continue
            matches = [(overlap(b, old), j) for j, (old, _) in enumerate(self.previous)]
            best, j = max(matches, default=(0, -1))
            n = 1
            if best >= 0.45:
                n = min(needed, self.previous.pop(j)[1] + 1)
            current.append((b, n))
            if n == needed and b.score < self.confidence:
                people[i] = replace(b, adaptive=True)
        self.previous = current
        return people


class TrackFusion:
    """Preserve primary box geometry and recover brief gaps from focus evidence."""

    def __init__(self, buffer, confidence=0.45, *, temporal=True, occlusion=False):
        self.occlusion = occlusion
        self.motion = {}
        self.temporal = temporal
        self.history = deque(maxlen=5)
        self.confidence = confidence
        self.support = []
        self.crop_time = None
        self.window = min(0.4, buffer / 30)
        self.recent = {}
        self.shape = None
        self.last = None
        self.preview = []
        self.recovered = 0
        self.confirmed = 0

    def track(self, tracker, full, focused, w, h, t, *, sampled):
        inputs = self.primary(full, focused, w, h, t, sampled=sampled)
        if self.temporal and (self.last is None or t != self.last):
            self.history.append((t, full))
        linked = tracker.update(inputs, w, h, timestamp=t)
        return self.update(full, focused, linked, w, h, t)

    def primary(self, full, focused, w, h, t, *, sampled):
        """Keep full-frame coordinates. Admit weak boxes on persistent agreement."""
        if self.shape != (w, h) or (self.last is not None and t < self.last):
            self.support = []
            self.crop_time = None
            self.recent.clear()
            self.history.clear()
        result = list(full)
        for i, (base, proposal) in enumerate(zip(full, focused)):
            if proposal.adaptive and not any(
                0 <= t - seen <= self.window and overlap(base, old) >= 0.3
                for seen, old in self.recent.values()
            ):
                result[i] = replace(base, adaptive=True)
        if not sampled or t == self.crop_time:
            return result
        if self.crop_time is not None and t - self.crop_time > 0.5:
            self.support = []
        # At low frame rates the next ByteTrack confirmation also costs
        # a full sampling interval. Require two crop checks instead of three.
        needed = 2 if self.last is not None and t - self.last >= 0.2 - 1e-8 else 3
        self.crop_time = t
        current = []
        for i, (base, proposal) in enumerate(zip(full, focused)):
            if not (
                self.confidence * 2 / 3 <= base.score < self.confidence
                and proposal.score >= max(0.6, self.confidence)
                and overlap(base, proposal) >= 0.7
            ):
                continue
            matches = [
                j
                for j, (prev, _) in enumerate(self.support)
                if overlap(base, prev) > 0.6
            ]
            count = 1
            if len(matches) == 1:
                count = min(3, self.support.pop(matches[0])[1] + 1)
            elif not matches and self.temporal and needed == 3:
                # A consistent lead-in can shorten confirmation by one crop.
                sustained = sum(
                    any(
                        x.score >= max(0.1, self.confidence * 4 / 9)
                        and overlap(x, base) > 0.6
                        for x in row
                    )
                    for seen, row in self.history
                    if 0 < t - seen <= 0.2 + 1e-8
                )
                if sustained >= 4:
                    count = 2
            current.append((base, count))
            if count >= needed:
                result[i] = replace(base, adaptive=True)
                self.confirmed += 1
        self.support = current
        return result

    def update(self, full, focused, linked, w, h, t):
        self.preview = []
        if self.shape != (w, h) or (self.last is not None and t < self.last):
            self.recent.clear()
            self.motion.clear()
        if t == self.last and self.shape == (w, h):
            return linked
        self.last, self.shape = t, (w, h)
        self.recent = {
            k: item
            for k, item in self.recent.items()
            if t - item[0] <= self.window + 1e-9
        }
        active = {b.id for b in linked}
        if self.occlusion:
            self.motion = {k: v for k, v in self.motion.items() if k in self.recent}
            for b in linked:
                if b.id in self.recent:
                    self.motion[b.id] = self.recent[b.id]
        self.recent.update({b.id: (t, b) for b in linked})
        missing = [(k, b) for k, (_, b) in self.recent.items() if k not in active]
        # Focus.merge replaces promoted boxes in place and appends new boxes.
        proposals = [b for i, b in enumerate(focused) if i >= len(full) or b != full[i]]
        if self.occlusion and missing:
            # Only a fresh measurement may bridge a short loss. Predict a
            # search position, never a box for the event engine.
            predicted = []
            for key, old in missing:
                if key not in self.motion:
                    continue
                prev_time, prev = self.motion[key]
                seen = self.recent[key][0]
                if not 0 < seen - prev_time <= 0.25 or t - seen > 0.25:
                    continue
                x, y, r, s = old.xyxy
                a, b, u, v = prev.xyxy
                ratio = min(2, (t - seen) / (seen - prev_time))
                dx = (x + r - a - u) * ratio / 2
                dy = (y + s - b - v) * ratio / 2
                if abs(dx) <= (r - x) * 0.5 and abs(dy) <= (s - y) * 0.5:
                    predicted.append(
                        (key, replace(old, xyxy=(x + dx, y + dy, r + dx, s + dy)))
                    )
            if predicted:
                proposals.extend(
                    b
                    for b in full
                    if b.score >= 0.2
                    and any(overlap(b, p) >= 0.55 for _, p in predicted)
                )
        candidates = []
        for b in sorted(proposals, key=lambda x: -x.score):
            if any(overlap(b, other) >= 0.3 for other in linked):
                continue
            if any(overlap(b, other) >= 0.3 for other in candidates):
                continue
            candidates.append(b)
        result = list(linked)
        # Only unique one-to-one matches qualify. Never refresh the timer
        # from a recovery or let a chain of crops preserve an expired ID.
        matches = [
            [k for k, old in missing if overlap(b, old) >= 0.5] for b in candidates
        ]
        if self.occlusion and missing:
            for ids, b in zip(matches, candidates):
                ids.extend(
                    k for k, p in predicted if k not in ids and overlap(b, p) >= 0.55
                )
        for b, ids in zip(candidates, matches):
            if len(ids) == 1 and sum(ids[0] in m for m in matches) == 1:
                result.append(replace(b, id=ids[0]))
                self.recovered += 1
            elif not b.recovery_only and b in focused:
                self.preview.append(b)
        return result
