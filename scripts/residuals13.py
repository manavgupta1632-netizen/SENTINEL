"""Per-event support diagnostics on the nine original CAVIAR development clips."""

import json
from scripts.zone_trace13 import (
    OUT,
    DEST,
    inputs,
    annotations,
    Box,
    ByteTracker,
    Spatial,
    Zone,
    pair_boxes,
    digest,
)


def evidence_check(cases):
    """Flag time matches without even one overlapping pedestrian annotation."""
    return [
        dict(
            scene=name,
            zone=e["zone"],
            kind=e["kind"],
            time=e["time"],
            observations=e["observations"],
            status=e["status"],
        )
        for name, events in cases.items()
        for e in events
        if e["matched"] == 0
    ]


def audit(name, row, expected):
    cache = json.loads((OUT / f"yolox-{name}.json").read_text())
    if (
        digest(row["file"]) != row["hash"]
        or row["hash"] != cache["hash"]
        or len(cache["frames"]) != row["frames"]
    ):
        raise ValueError(name)
    labels = [{} for _ in cache["frames"]]
    for _, i, _, xy, k, _ in annotations(name, len(labels)):
        labels[i][k] = xy
    dwell = {z["name"]: z["dwell"] for z in row["zones"]}
    engine = Spatial(
        [Zone.model_validate(z) for z in row["zones"]],
        movement=True,
        min_coverage=0.8,
        edge_support=True,
    )
    tracker = ByteTracker(0.45, buffer=21, overlap=0.15, timing=True)
    history = {}
    cases = []
    for i, (t, boxes) in enumerate(cache["frames"]):
        det = tracker.update([Box(tuple(xy), s) for xy, s in boxes], 384, 288, t)
        links = {v: k for k, v in pair_boxes(labels[i], det).items()}
        engine.expire(t)
        for b in det:
            events = engine.update(
                b.id,
                t,
                b.foot(384, 288),
                score=b.score,
                prior=tracker.starts.get(b.id),
                width=(b.xyxy[2] - b.xyxy[0]) / 384,
            )
            seq = history.setdefault(b.id, [])
            seq.append(
                dict(
                    frame=i, box=b.xyxy, score=round(b.score, 4), label=links.get(b.id)
                )
            )
            for e in events:
                key = (e.zone, e.kind, round(t, 2))
                if not expected.get(key):
                    raise ValueError(key)
                status = expected[key].pop()
                duration = (
                    75
                    if e.kind == "stationary"
                    else round(25 * dwell[e.zone])
                    if e.kind == "presence"
                    else 12
                )
                window = [a for a in seq if i - a["frame"] <= duration]
                cases.append(
                    dict(
                        status=status,
                        zone=e.zone,
                        kind=e.kind,
                        time=t,
                        track=b.id,
                        reason=e.explanation,
                        observations=len(window),
                        matched=sum(a["label"] is not None for a in window),
                        history=seq.copy(),
                    )
                )
    if any(expected.values()):
        raise ValueError("Replay differs from saved observations")
    return cases


if __name__ == "__main__":
    rows = inputs()
    records = json.loads((DEST / "guard.json").read_text())["yolox"]["development"][
        "cases"
    ]
    result = {}
    for name, row in rows.items():
        if row["split"] != "development":
            continue
        expected = {}
        for rec in records:
            if rec["scene"] == name and rec["actual"] is not None:
                expected.setdefault(
                    (rec["zone"], rec["kind"], rec["actual"]), []
                ).append(rec["status"])
        result[name] = audit(name, row, expected)
    (DEST / "residuals.json").write_text(json.dumps(result, indent=2))
    (DEST / "unsupported.json").write_text(json.dumps(evidence_check(result), indent=2))
    for name, events in result.items():
        print(
            name,
            [
                (e["kind"], e["status"], e["time"], e["matched"], e["observations"])
                for e in events
            ],
        )
