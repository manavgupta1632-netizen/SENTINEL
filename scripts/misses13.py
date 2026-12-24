"""Attribute MOT17 misses to the first insufficient evidence in each visit."""

import json
from collections import Counter
from scripts.continuity13 import LENGTH, OUT, read_scene, ByteTracker, Spatial, ZONES
from scripts.mot_long13 import replay, visits
from backend.app.services.evaluation import iou
from scripts.continuity13 import defaults, publish


def reason(raw, row, times):
    if row["matched"]:
        return "matched"
    required = (row["samples"] + 1) // 2
    if raw < required:
        return "insufficient detector overlap"
    if row["supported"] < required:
        return "insufficient tracked overlap"
    if row["best_track_samples"] < required:
        return "split IDs"
    if not times:
        return "no dwell alert on qualifying ID"
    if min(map(abs, times)) > 15:
        return "alert outside tolerance"
    return "competing reference"


def diagnose(labels, boxes, result, trace):
    records = []
    for (key, end), row in zip(visits(labels), result["visits"], strict=True):
        window = range(end - 60, end + 1)
        # Optimistic upper bound. A raw box may overlap multiple references.
        raw = sum(
            any(iou(labels[f][key], xy) >= 0.5 for xy, _ in boxes[f]) for f in window
        )
        hits = Counter(trace["pairs"][f].get(key) for f in window)
        times = [f - end for track, f in trace["predictions"] if hits[track] >= 31]
        records.append(
            dict(
                reference=key,
                frame=end,
                raw=raw,
                offsets=times,
                reason=reason(raw, row, times),
                **row,
            )
        )
    return records


def main():
    cfg = defaults()
    runs = {1: ([], []), 6: ([], [])}
    counts = Counter()
    scenes = {}
    for scene in LENGTH:
        labels, boxes = read_scene(scene)
        trace = {}
        result = replay(
            labels,
            boxes,
            1,
            tracker=ByteTracker(0.45, overlap=0.15),
            engine=Spatial(ZONES, min_coverage=0.8, frame_edge=False),
            trace=trace,
        )
        rows = diagnose(labels, boxes, result, trace)
        counts.update(row["reason"] for row in rows)
        scenes[scene] = rows
        for step, (prior, current) in runs.items():
            revised = replay(
                labels,
                boxes[::step],
                step,
                tracker=ByteTracker(
                    0.45, overlap=cfg.track_overlap, buffer=cfg.track_buffer
                ),
                engine=Spatial(ZONES, min_coverage=cfg.dwell_coverage),
            )
            previous = (
                result
                if step == 1
                else replay(
                    labels,
                    boxes[::step],
                    step,
                    tracker=ByteTracker(0.45, overlap=0.15),
                    engine=Spatial(ZONES, min_coverage=0.8, frame_edge=False),
                )
            )
            if step == 1:
                for row, new in zip(rows, revised["visits"], strict=True):
                    row["revised_match"] = new["matched"]
            print(scene, step, revised["metrics"], revised["tracking"], flush=True)
            current.append(
                dict(
                    step=step,
                    overlap=cfg.track_overlap,
                    coverage=cfg.dwell_coverage,
                    buffer=cfg.track_buffer,
                    frame_edge=True,
                    **revised,
                )
            )
            prior.append(previous)
        print(
            scene,
            [
                (r["frame"], r["raw"], r["supported"], r["offsets"])
                for r in rows
                if not r["matched"] and r["raw"] >= 31
            ],
        )
    print(counts)
    (OUT / "misses.json").write_text(
        json.dumps(dict(counts=counts, scenes=scenes), indent=2)
    )
    publish(runs)


if __name__ == "__main__":
    main()
