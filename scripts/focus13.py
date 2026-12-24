"""Compare baseline, adaptive gating, one focus crop and both on the same frames."""

import json
from statistics import mean
from time import perf_counter
from backend.app.vision.focus import Focus, Box, TrackFusion
from backend.app.services.evaluation import scores
from scripts.continuity13 import read_scene, defaults, ByteTracker, Spatial, ZONES
from scripts.mot_long13 import replay, pair_boxes
from scripts.focus_cache13 import OUT, LENGTH, HASHES, MODEL_SHA, REGION


def small(xy):
    x, y, r, s = xy
    return s - y < 80 and 0.3 < (x + r) / 1920 < 0.7


def run(
    labels,
    full,
    crops,
    zoom,
    adaptive,
    step,
    conservative,
    stable=False,
    temporal=False,
    refined=False,
):
    cfg = defaults()
    focus = Focus(
        REGION,
        0.45,
        adaptive,
        conservative=conservative,
        temporal=temporal,
        perspective=refined and zoom,
        occlusion=refined and zoom,
    )
    records = []
    primary = []
    fusion = (
        TrackFusion(cfg.track_buffer, temporal=temporal, occlusion=refined and zoom)
        if stable and (zoom or adaptive)
        else None
    )
    matched = actual = predicted = 0
    elapsed = 0
    for i in range(0, len(labels), step):
        start = perf_counter()
        raw = [Box(tuple(x), c) for x, c in full[i]]
        extra = (
            [Box(tuple(x), c) for x, c in crops[i // 6]] if zoom and i % 6 == 0 else []
        )
        boxes = focus.merge(raw, extra, 960, 540, i / 30) if zoom or adaptive else raw
        elapsed += perf_counter() - start
        records.append(boxes)
        primary.append(raw)
        truth = {k: xy for k, xy in labels[i].items() if small(xy)}
        keep = [
            b
            for b in boxes
            if not b.recovery_only
            and (b.score >= 0.45 or b.adaptive or b.corroborated)
            and small(b.xyxy)
        ]
        matched += len(pair_boxes(truth, keep))
        actual += len(truth)
        predicted += len(keep)
    result = replay(
        labels,
        records,
        step,
        tracker=ByteTracker(
            0.45, overlap=cfg.track_overlap, buffer=cfg.track_buffer, timing=refined
        ),
        engine=Spatial(ZONES, min_coverage=cfg.dwell_coverage, edge_support=temporal),
        fusion=fusion,
        primary=primary,
    )
    return dict(
        small=scores(matched, predicted, actual),
        tracked=result["tracking"],
        events=result["metrics"],
        ms=elapsed * 1000 / len(records),
        recovered=fusion.recovered if fusion else 0,
        confirmed=fusion.confirmed if fusion else 0,
    )


def pool(rows, field):
    tp, fp, fn = [sum(r[field][k] for r in rows) for k in ("tp", "fp", "fn")]
    return scores(tp, tp + fp, tp + fn)


def main(step=6, conservative=True, stable=False, temporal=False, refined=False):
    scenes = {}
    full_ms = []
    crop_ms = []
    for scene, size in LENGTH.items():
        labels, full = read_scene(scene)
        data = json.loads((OUT / f"focus-{scene}.json").read_text())
        if (
            data["video"] != HASHES[scene + ".mp4"]
            or data["model"] != MODEL_SHA
            or tuple(data["region"]) != REGION
            or data["step"] != 6
            or len(data["crops"]) != size // 6
        ):
            raise ValueError("Wrong crop cache")
        full_ms.extend(data["full_ms"])
        crop_ms.extend(data["crop_ms"])
        scenes[scene] = {}
        for name, zoom, adaptive in [
            ("baseline", False, False),
            ("adaptive", False, True),
            ("crop", True, False),
            ("both", True, True),
        ]:
            row = run(
                labels,
                full,
                data["crops"],
                zoom,
                adaptive,
                step,
                conservative,
                stable,
                temporal,
                refined,
            )
            scenes[scene][name] = row
            print(
                scene,
                name,
                row["small"]["tp"],
                row["events"]["tp"],
                row["events"]["fp"],
                row["tracked"]["switches"],
                flush=True,
            )
    summary = {}
    for name in scenes["02"]:
        rows = [scene[name] for scene in scenes.values()]
        summary[name] = dict(
            small=pool(rows, "small"),
            tracked=pool(rows, "tracked"),
            events=pool(rows, "events"),
            switches=sum(r["tracked"]["switches"] for r in rows),
            recovered=sum(r["recovered"] for r in rows),
            confirmed=sum(r["confirmed"] for r in rows),
            preparation_ms=mean(r["ms"] for r in rows),
        )
        print(name, summary[name], flush=True)
    report = dict(
        step=step,
        full_ms=mean(full_ms),
        crop_ms=mean(crop_ms),
        summary=summary,
        scenes=scenes,
    )
    label = (
        "temporal"
        if temporal
        else "stable"
        if stable
        else "guarded"
        if conservative
        else "results"
    )
    if refined:
        label = "refined"
    (OUT / f"focus-{label}-{step}.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--step", type=int, choices=[1, 6], default=6)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--initial", action="store_true")
    modes.add_argument("--stable", action="store_true")
    modes.add_argument("--temporal", action="store_true")
    modes.add_argument("--refined", action="store_true")
    args = parser.parse_args()
    main(
        args.step,
        not args.initial,
        args.stable or args.temporal or args.refined,
        args.temporal or args.refined,
        args.refined,
    )
