"""Per-trajectory diagnostics on local 5 Hz MOT15 samples."""

import json
from collections import defaultdict

from backend.app.vision.detection import Box
from backend.app.vision.tracking import ByteTracker
from scripts.mot15_review import MODEL_SHA, OUT, SCENES, band, pair_boxes


def summarize(rows):
    last = None
    previous = None
    after_gap = 0
    switches = gap = longest = tracked = small = missed = weak = small_tracks = 0
    for i, is_small, hit, proposal, track in rows:
        if previous is None or i != previous + 1:
            last = None
            gap = 0
        previous = i
        if is_small:
            small += 1
            missed += int(not hit)
            weak += int(not hit and proposal)
            small_tracks += int(track is not None)
        if track is None:
            gap += 1
            longest = max(longest, gap)
        else:
            tracked += 1
            if last is not None and track != last:
                switches += 1
                after_gap += int(gap > 0)
            last = track
            gap = 0
    return {
        "n": len(rows),
        "tracked": tracked,
        "switches": switches,
        "after_gap": after_gap,
        "longest_unmatched": longest,
        "small": small,
        "small_missed": missed,
        "proposal_only": weak,
        "small_tracked": small_tracks,
    }


def replay(records, baseline, *, buffer=21, overlap=0.15, trace=None, observe=None):
    tracker = ByteTracker(0.45, buffer=buffer, overlap=overlap, timing=True)
    histories = defaultdict(list)
    counts = {k: [0, 0] for k in baseline["matched_total"]}
    if len(records) != baseline["sampled"]:
        raise ValueError("Incomplete samples")
    for i, (t, w, h, refs, raw) in enumerate(records):
        if abs(t - i / 5) > 0.002:
            raise ValueError("Timestamp mismatch")
        boxes = [Box(tuple(xy), score) for xy, score in raw]
        hits = pair_boxes(refs, [b for b in boxes if b.score >= 0.45])
        proposals = pair_boxes(refs, boxes)
        linked = tracker.update(boxes, w, h, t)
        tracks = pair_boxes(refs, linked)
        if observe is not None:
            observe(i, t, w, h, linked, tracks, tracker.starts)
        if trace is not None:
            trace.append(
                (set(refs), set(hits), set(proposals), tracks, {b.id for b in linked})
            )
        for k, (_, y, _, b) in refs.items():
            group = band(b - y)
            counts[group][0] += int(k in hits)
            counts[group][1] += 1
            histories[k].append(
                (i, group == "under40", k in hits, k in proposals, tracks.get(k))
            )
    if counts != baseline["matched_total"]:
        raise ValueError("Detection replay changed")
    return {k: summarize(rows) for k, rows in histories.items()}


def main():
    cache = json.loads((OUT / "samples.json").read_text())
    base = json.loads((OUT / "recall.json").read_text())
    if cache["model"] != MODEL_SHA:
        raise ValueError("Checkpoint mismatch")
    result = {}
    for scene in SCENES:
        rows = replay(cache["records"][scene], base[scene])
        totals = {
            key: sum(v[key] for v in rows.values())
            for key in (
                "n",
                "tracked",
                "switches",
                "after_gap",
                "small",
                "small_missed",
                "proposal_only",
                "small_tracked",
            )
        }
        result[scene] = {"total": totals, "labels": rows}
        print(scene, totals)
        for k, v in rows.items():
            if v["small"] or v["switches"]:
                print(k, v)
    (OUT / "continuity.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
