"""Local case audit of the nine locked V1.2 clips. No model inference required."""

import json
import csv
import hashlib
from collections import Counter
from scripts.reliability import (
    FROZEN,
    OUT,
    DATA,
    ROOT,
    annotations,
    flatten,
    Box,
    ByteTracker,
    Zone,
    Spatial,
)
from backend.app.services.evaluation import audit_events, box_metrics

DEST = ROOT / "reports/v13"


def diagnose(row, evidence):
    if row["status"] == "duplicate":
        return "duplicate"
    if row["status"] == "extra":
        return "review extra"
    if not evidence["raw_frames"]:
        return "no raw support"
    if not evidence["track_frames"]:
        return "no track support"
    if row["kind"] == "presence" and evidence["max_visit"] < evidence["dwell"]:
        return "short tracked visit"
    return "review timing and geometry"


def audit():
    truth = []
    raw = []
    tracks = []
    refs = []
    pred = []
    evidence = {}
    for name, row in json.loads(FROZEN.read_text()).items():
        cache = json.loads((OUT / f"yolox-{name}.json").read_text())
        clip = DATA / "extra" / row["path"]
        if not (
            cache["hash"]
            == row["hash"]
            == hashlib.sha256(clip.read_bytes()).hexdigest()
            and len(cache["frames"]) == row["frames"]
        ):
            raise ValueError(name)
        truth.extend(annotations(name, row["frames"]))
        refs.extend(flatten(name, row["reference"]))
        tracker = ByteTracker()
        engine = Spatial([Zone.model_validate(z) for z in row["zones"]], movement=True)
        for i, (t, boxes) in enumerate(cache["frames"]):
            det = [Box(tuple(b), s) for b, s in boxes]
            high = [b for b in det if b.score >= 0.45]
            tracked = tracker.update(det, 384, 288, timestamp=t)
            engine.expire(t)
            raw.extend((name, i, "person", b.xyxy, None, b.score) for b in high)
            tracks.extend((name, i, "person", b.xyxy, b.id, b.score) for b in tracked)
            for b in tracked:
                pred.extend(
                    flatten(
                        name,
                        [
                            (e.zone, e.kind, round(t, 2))
                            for e in engine.update(b.id, t, b.foot(384, 288))
                        ],
                    )
                )
            for z, g in engine.regions:

                def support(seq):
                    return any(
                        abs(g.shape.distance(point(b))) <= 0.05
                        if g.line
                        else g.side(b.foot(384, 288))
                        for b in seq
                    )

                ages = [
                    t - v.start
                    for (_, zone), v in engine.states.items()
                    if zone == z.name and v.side and v.t == t
                ]
                evidence.setdefault((name, z.name), []).append(
                    (t, support(high), support(tracked), max(ages, default=0), z.dwell)
                )
    result = audit_events(refs, pred)
    if [result["metrics"][k] for k in ("tp", "fp", "fn")] != [16, 9, 22]:
        raise ValueError("The replay no longer reproduces the V1.2 baseline")
    rows = []
    for r in result["cases"]:
        if r["status"] == "matched":
            continue
        time = r["actual"] if r["expected"] is None else r["expected"]
        frames = evidence[r["scene"], r["zone"]]
        dwell = frames[0][-1]
        start = time - ({"presence": dwell, "stationary": 3}.get(r["kind"], 0)) - 0.5
        window = [f for f in frames if start <= f[0] <= time + 0.5]
        r.update(
            raw_frames=sum(int(f[1]) for f in window),
            track_frames=sum(int(f[2]) for f in window),
            max_visit=round(max(f[3] for f in window), 3),
            dwell=dwell,
        )
        r["signal"] = diagnose(r, r)
        rows.append(r)
    DEST.mkdir(parents=True, exist_ok=True)
    with (DEST / "audit.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(
        events=result["metrics"],
        raw=box_metrics(truth, raw),
        tracked=box_metrics(truth, tracks),
        signals=Counter(r["signal"] for r in rows),
    )
    (DEST / "audit.json").write_text(json.dumps(summary, indent=2))
    print(summary)


def point(box):
    from shapely.geometry import Point

    return Point(box.foot(384, 288))


if __name__ == "__main__":
    audit()
