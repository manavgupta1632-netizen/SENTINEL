"""Audit selective-crop visit errors and visibility on local MOT17 development caches."""

import argparse
import csv
import json
from collections import Counter
from statistics import median
from zipfile import ZipFile

from scripts.focus13 import (
    REGION,
    OUT,
    LENGTH,
    HASHES,
    MODEL_SHA,
    read_scene,
    defaults,
    Focus,
    Box,
    TrackFusion,
    ByteTracker,
    Spatial,
    ZONES,
)
from scripts.mot_long13 import DATA, pair_boxes, replay, visits
from scripts.misses13 import diagnose
from backend.app.services.evaluation import scores


def extra_reason(track, end, pairs, refs):
    hits = Counter(
        k for f in range(end - 60, end + 1) for k, v in pairs[f].items() if v == track
    )
    key, count = hits.most_common(1)[0] if hits else (None, 0)
    offsets = [end - f for k, f in refs if k == key]
    if count < 31:
        reason = (
            "fragmented support"
            if sum(hits.values()) >= 31
            else "insufficient label overlap"
        )
    elif not offsets:
        reason = "no qualifying visit"
    elif min(map(abs, offsets)) > 15:
        reason = "outside timing window"
    else:
        reason = "competing or insufficient reference-window support"
    return dict(
        track=track,
        frame=end,
        reference=key,
        hits=count,
        offsets=offsets,
        reason=reason,
    )


def audit(scene, focus, fusion, *, timing=False):
    labels, raw = read_scene(scene)
    data = json.loads((OUT / f"focus-{scene}.json").read_text())
    if (
        data["model"] != MODEL_SHA
        or data["video"] != HASHES[scene + ".mp4"]
        or tuple(data["region"]) != REGION
        or data["step"] != 6
        or len(data["crops"]) * 6 != len(labels)
    ):
        raise ValueError("Mismatched crop cache")
    with ZipFile(DATA / "MOT17Labels.zip") as z:
        lines = z.read(f"train/MOT17-{scene}-FRCNN/gt/gt.txt").decode().splitlines()
        vis = {(int(r[0]) - 1, int(r[1])): float(r[8]) for r in csv.reader(lines)}
    primary = []
    records = []
    hits = []
    predicted = 0
    for f, boxes in enumerate(raw):
        full = [Box(tuple(x), c) for x, c in boxes]
        crop = (
            [Box(tuple(x), c) for x, c in data["crops"][f // 6]] if f % 6 == 0 else []
        )
        row = focus.merge(full, crop, 960, 540, f / 30)
        primary.append(full)
        records.append(row)
        accepted = [
            b
            for b in row
            if not b.recovery_only and (b.score >= 0.45 or b.adaptive or b.corroborated)
        ]
        hits.append(pair_boxes(labels[f], accepted))
        predicted += len(accepted)
    cfg = defaults()
    trace = {}
    result = replay(
        labels,
        records,
        1,
        primary=primary,
        fusion=fusion,
        trace=trace,
        tracker=ByteTracker(
            0.45, overlap=cfg.track_overlap, buffer=cfg.track_buffer, timing=timing
        ),
        engine=Spatial(
            ZONES, min_coverage=cfg.dwell_coverage, edge_support=focus.temporal
        ),
    )
    refs = visits(labels)
    errors = diagnose(
        labels, [[(b.xyxy, b.score) for b in row] for row in records], result, trace
    )
    for row in errors:
        k = row["reference"]
        window = range(row["frame"] - 60, row["frame"] + 1)
        row.update(
            visibility=median(vis[f, k] for f in window),
            height=median(labels[f][k][3] - labels[f][k][1] for f in window),
        )
    extras = [extra_reason(k, f, trace["pairs"], refs) for k, f in trace["extras"]]
    groups = {}
    for f, people in enumerate(labels):
        for k, (x, y, r, b) in people.items():
            v = vis[f, k]
            for name, keep in [
                ("all", True),
                ("small", b - y < 80),
                ("partial", 0 < v < 1),
                ("heavy", 0 < v < 0.5),
                ("small_partial", b - y < 80 and 0 < v < 1),
            ]:
                if keep:
                    c = groups.setdefault(name, Counter())
                    c.update(
                        total=1,
                        detected=int(k in hits[f]),
                        tracked=int(k in trace["pairs"][f]),
                    )
    return dict(
        visits=errors,
        extras=extras,
        groups=groups,
        events=result["metrics"],
        tracking=result["tracking"],
        predicted=predicted,
    )


def export_cases():
    before, after = [
        json.loads((OUT / f"audit-{name}.json").read_text())["scenes"]
        for name in ("crop", "temporal")
    ]
    columns = [
        "scene",
        "case",
        "frame",
        "seconds",
        "reference",
        "temporary_id",
        "diagnosis",
        "raw_frames",
        "best_matched_frames",
        "median_height_px",
        "median_visibility",
        "alert_offsets_frames",
        "revised_visit_matched",
    ]
    with (OUT / "visit-audit.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        for scene, data in before.items():
            revised = {(r["reference"], r["frame"]): r for r in after[scene]["visits"]}
            for row in data["visits"]:
                if row["matched"]:
                    continue
                new = revised[row["reference"], row["frame"]]
                writer.writerow(
                    [
                        "MOT17-" + scene,
                        "miss",
                        row["frame"],
                        round(row["seconds"], 3),
                        row["reference"],
                        None,
                        row["reason"],
                        row["raw"],
                        row["best_track_samples"],
                        row["height"],
                        row["visibility"],
                        json.dumps(row["offsets"]),
                        new["matched"],
                    ]
                )
            for row in data["extras"]:
                writer.writerow(
                    [
                        "MOT17-" + scene,
                        "extra",
                        row["frame"],
                        round(row["frame"] / 30, 3),
                        row["reference"],
                        row["track"],
                        row["reason"],
                        None,
                        row["hits"],
                        None,
                        None,
                        json.dumps(row["offsets"]),
                        None,
                    ]
                )


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--prior", action="store_true")
    modes.add_argument("--export", action="store_true")
    args = parser.parse_args()
    if args.export:
        export_cases()
        return
    temporal = not args.prior
    scenes = {}
    groups = {}
    for scene in LENGTH:
        r = audit(
            scene,
            Focus(REGION, 0.45, False, temporal=temporal),
            TrackFusion(defaults().track_buffer, temporal=temporal),
        )
        scenes[scene] = r
        for k, v in r["groups"].items():
            groups.setdefault(k, Counter()).update(v)
        print(scene, r["events"], r["tracking"]["switches"], flush=True)
    missed = [v for r in scenes.values() for v in r["visits"] if not v["matched"]]
    extras = [v for r in scenes.values() for v in r["extras"]]
    summary = dict(
        misses=Counter(r["reason"] for r in missed),
        extras=Counter(r["reason"] for r in extras),
        small_misses=sum(v["height"] < 80 for v in missed),
        low_visibility_misses=sum(v["visibility"] < 0.5 for v in missed),
        groups=groups,
        detector=scores(
            groups["all"]["detected"],
            sum(r["predicted"] for r in scenes.values()),
            groups["all"]["total"],
        ),
    )
    print(summary)
    target = "audit-temporal.json" if temporal else "audit-crop.json"
    (OUT / target).write_text(
        json.dumps(dict(summary=summary, scenes=scenes), indent=2)
    )


if __name__ == "__main__":
    main()
