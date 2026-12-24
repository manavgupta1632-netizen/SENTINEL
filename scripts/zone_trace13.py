"""Trace CAVIAR zone transitions from local XML and cached detector outputs."""

import json
from collections import Counter
from scripts.compare13 import (
    inputs,
    OUT,
    annotations,
    Spatial,
    Zone,
    ByteTracker,
    Box,
    digest,
)
from scripts.mot_long13 import pair_boxes
from scripts.windows13 import OUT as DEST

ZONES = {
    "Meet_Crowd": "Hall",
    "Browse1-additional": "Lobby",
    "Meet_WalkSplit": "Waiting",
}


def trace(name, row, rotated=None):
    cache = json.loads((OUT / f"yolox-{name}.json").read_text())
    if (
        digest(row["file"]) != row["hash"]
        or cache["hash"] != row["hash"]
        or len(cache["frames"]) != row["frames"]
    ):
        raise ValueError("Invalid clip cache")
    if rotated is not None:
        cache["frames"] = [
            (t, boxes) for (t, _), boxes in zip(cache["frames"], rotated, strict=True)
        ]
    zone = next(
        Zone.model_validate(z) for z in row["zones"] if z["name"] == ZONES[name]
    )
    engine = Spatial([zone], min_coverage=0.8, edge_support=True)
    tracker = ByteTracker(0.45, buffer=21, overlap=0.15, timing=True)
    labels = [{} for _ in cache["frames"]]
    for _, i, _, xy, k, _ in annotations(name, len(labels)):
        labels[i][k] = xy
    raw_hits = []
    strong = []
    linked = []
    tracks = []
    predictions = []
    changes = []
    last = {}
    (x, y), _, (r, b), _ = zone.points
    for i, (t, boxes) in enumerate(cache["frames"]):
        if abs(t - i / 25) > 0.001:
            raise ValueError(t)
        raw = [Box(tuple(xy), s) for xy, s in boxes]
        det = tracker.update(raw, 384, 288, t)
        tracks.append({a.id: a for a in det})
        truth = labels[i]
        raw_hits.append(pair_boxes(truth, raw))
        strong.append(pair_boxes(truth, [a for a in raw if a.score >= 0.45]))
        linked.append(pair_boxes(truth, det))
        for k, xy in truth.items():
            px, py = Box(xy, 1).foot(384, 288)
            inside = x < px < r and y < py < b
            if last.get(k) == (i - 1, not inside):
                changes.append((k, i, "entry" if inside else "exit"))
            last[k] = i, inside
        engine.expire(t)
        for a in det:
            for e in engine.update(
                a.id, t, a.foot(384, 288), score=a.score, prior=tracker.starts.get(a.id)
            ):
                if e.kind in ("entry", "exit"):
                    predictions.append((a.id, i, e.kind))
    refs = []
    for k, i, kind in changes:
        window = range(max(0, i - 12), min(len(labels), i + 13))
        refs.append(
            dict(
                label=k,
                kind=kind,
                time=i / 25,
                samples=sum(k in labels[f] for f in window),
                raw=sum(k in raw_hits[f] for f in window),
                strong=sum(k in strong[f] for f in window),
                tracks=Counter(linked[f][k] for f in window if k in linked[f]),
            )
        )
    events = []
    for track, i, kind in predictions:
        window = range(max(0, i - 12), min(len(labels), i + 13))
        seq = [
            (f / 25, tracks[f][track].xyxy, round(tracks[f][track].score, 3))
            for f in window
            if track in tracks[f]
        ]
        events.append(
            dict(
                track=track,
                time=i / 25,
                kind=kind,
                box=tracks[i][track].xyxy,
                score=tracks[i][track].score,
                labels=Counter(
                    k for f in window for k, v in linked[f].items() if v == track
                ),
                seq=seq,
            )
        )
    return dict(
        frozen=[e for e in row["reference"] if e[1] in ("entry", "exit")],
        changes=refs,
        events=events,
    )


if __name__ == "__main__":
    import argparse
    from scripts.windows13 import extract, frames, cv2

    parser = argparse.ArgumentParser()
    parser.add_argument("--rotate", action="store_true")
    rotate = parser.parse_args().rotate
    rows = inputs()
    DEST.mkdir(exist_ok=True)
    rotated = {}
    if rotate:
        cv2.setNumThreads(1)
        scenes = {}
        for name in ZONES:
            row = rows[name]
            samples = [(t, img, None) for t, img in frames(row["file"])]
            if len(samples) != row["frames"] or digest(row["file"]) != row["hash"]:
                raise ValueError(name)
            scenes[name] = (dict(hash=row["hash"]), samples)
        rotated = extract("yolox", scenes, "cw", zone_replay=True)["boxes"]
    result = {name: trace(name, rows[name], rotated.get(name)) for name in ZONES}
    (DEST / ("zone_rotated.json" if rotate else "zone_trace.json")).write_text(
        json.dumps(result, indent=2)
    )
    for name, r in result.items():
        print(name, r["frozen"], r["changes"])
        for e in r["events"]:
            print({k: v for k, v in e.items() if k != "seq"})
