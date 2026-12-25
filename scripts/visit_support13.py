"""Replay annotated CAVIAR dwell windows with one-to-one box associations."""

import json
from collections import Counter
from statistics import median

from scripts.zone_trace13 import (
    DEST,
    OUT,
    Box,
    ByteTracker,
    Spatial,
    Zone,
    annotations,
    digest,
    inputs,
    pair_boxes,
)


def summarize(samples):
    if not samples:
        raise ValueError("Empty visit")
    ids = Counter(track for _, _, _, track in samples if track is not None)
    raw = sum(hit for _, hit, _, _ in samples)
    strong = sum(hit for _, _, hit, _ in samples)
    if not raw:
        stage = "no proposal match"
    elif not strong:
        stage = "no activation match"
    elif not ids:
        stage = "no tracked match"
    elif len(ids) > 1:
        stage = "multiple track IDs"
    else:
        stage = "inspect coverage and geometry"
    return {
        "frames": len(samples),
        "height": median(h for h, *_ in samples),
        "raw": raw,
        "strong": strong,
        "tracked": sum(ids.values()),
        "tracks": dict(ids),
        "stage": stage,
    }


def replay(name, row, data=None):
    if data is None:
        data = json.loads((OUT / f"yolox-{name}.json").read_text())
    if (
        data["hash"] != row["hash"]
        or digest(row["file"]) != row["hash"]
        or len(data["frames"]) != row["frames"]
    ):
        raise ValueError(name)
    labels = [{} for _ in data["frames"]]
    for _, i, _, xy, k, _ in annotations(name, len(labels)):
        labels[i][k] = xy
    zones = [Zone.model_validate(z) for z in row["zones"]]
    dwell = {z.name: z.dwell for z in zones}
    engine = Spatial(zones, movement=True)
    tracker = ByteTracker(0.45, buffer=21, overlap=0.15, timing=True)
    history = {}
    visits = []
    for i, (t, boxes) in enumerate(data["frames"]):
        raw = [Box(tuple(xy), score) for xy, score in boxes]
        hits = pair_boxes(labels[i], raw)
        strong = pair_boxes(labels[i], [b for b in raw if b.score >= 0.45])
        tracks = pair_boxes(labels[i], tracker.update(raw, 384, 288, t))
        for k, xy in labels[i].items():
            seq = history.setdefault(k, [])
            seq.append((t, (xy[3] - xy[1], k in hits, k in strong, tracks.get(k))))
            for e in engine.update(int(k), t, Box(xy, 1).foot(384, 288)):
                if e.kind == "presence":
                    samples = [
                        s for stamp, s in seq if stamp >= t - dwell[e.zone] - 1e-8
                    ]
                    visits.append(
                        {
                            "scene": name,
                            "zone": e.zone,
                            "time": round(t, 2),
                            "label": k,
                            **summarize(samples),
                        }
                    )
    return visits


def main():
    cases = json.loads((DEST / "guard.json").read_text())["yolox"]["development"][
        "cases"
    ]
    statuses = {}
    for c in cases:
        if c["kind"] == "presence" and c["expected"] is not None:
            statuses.setdefault((c["scene"], c["zone"], c["expected"]), []).append(
                c["status"]
            )
    visits = []
    for name, row in inputs().items():
        if row["split"] == "development":
            visits.extend(replay(name, row))
    if Counter((v["scene"], v["zone"], v["time"]) for v in visits) != {
        key: len(values) for key, values in statuses.items()
    }:
        raise ValueError([(v["scene"], v["zone"], v["time"]) for v in visits])
    for v in visits:
        states = set(statuses[v["scene"], v["zone"], v["time"]])
        v["status"] = next(iter(states)) if len(states) == 1 else "ambiguous"
        print(v)
    (DEST / "visit_support.json").write_text(json.dumps(visits, indent=2))


if __name__ == "__main__":
    main()
