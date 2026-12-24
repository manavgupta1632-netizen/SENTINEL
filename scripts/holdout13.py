"""Score frozen real-video windows with the development matching rules."""

import csv
import json
from scripts.holdout_labels13 import HASHES, OUT, paths, read, intervals
from scripts.holdout_cache13 import RATES, FOLLOWUP, REGION, MODEL_SHA, digest
from scripts.mot_long13 import (
    visits,
    assess,
    pair_boxes,
    Box,
    ByteTracker,
    Spatial,
    ZONES,
    defaults,
    scores,
)
from backend.app.vision.focus import Focus, TrackFusion


def references(labels, w, fps):
    spans = intervals(labels, w)
    refs = visits(labels, fps, w)
    other = [
        (k, a + 2 * fps) for k, seq in spans.items() for a, b in seq if b - a >= 2 * fps
    ]
    if sorted(refs) != sorted(other):
        raise ValueError("Disagreement on visit windows")
    return refs


def score(
    data,
    labels,
    refs,
    mode,
    *,
    tracker=None,
    trace=None,
    fusion=None,
    engine=None,
    resize_guard=False,
):
    cfg = defaults()
    w, h, fps = data["width"], data["height"], data["fps"]
    step = fps // 5
    cfg = cfg.model_copy(
        update=dict(focus_mode=mode, focus_region=REGION, confidence=0.45)
    )
    focus = Focus.from_config(cfg)
    fusion = fusion or TrackFusion(
        cfg.track_buffer, cfg.confidence, occlusion=focus.occlusion
    )
    tracker = tracker or ByteTracker(
        0.45, buffer=cfg.track_buffer, overlap=cfg.track_overlap, timing=True
    )
    engine = engine or Spatial(
        ZONES, min_coverage=cfg.dwell_coverage, edge_support=True
    )
    pairs = {}
    pred = []
    last = {}
    switches = matched = tracked = accepted = truth = 0
    for i, (full, crop) in enumerate(data["records"]):
        f = i * step
        t = f / fps
        raw = [Box(tuple(x), s) for x, s in full]
        extra = [Box(tuple(x), s) for x, s in crop] if focus.occlusion else []
        if mode == "off":
            boxes = raw
            linked = tracker.update(raw, w, h, timestamp=t)
        else:
            boxes = focus.merge(raw, extra, w, h, t)
            linked = fusion.track(tracker, raw, boxes, w, h, t, sampled=focus.occlusion)
        proposals = [
            b
            for b in boxes
            if not b.recovery_only and (b.score >= 0.45 or b.adaptive or b.corroborated)
        ]
        truth += len(labels[f])
        detected = pair_boxes(labels[f], proposals)
        matched += len(detected)
        if trace is not None:
            trace.setdefault("accepted", {})[f] = set(detected)
            trace.setdefault("available", {})[f] = set(pair_boxes(labels[f], boxes))
        accepted += len(proposals)
        pairs[f] = pair_boxes(labels[f], linked)
        tracked += len(linked)
        for k, identifier in pairs[f].items():
            switches += int(k in last and last[k] != identifier)
            last[k] = identifier
        engine.expire(t)
        for b in linked:
            for event in engine.update(
                b.id,
                t,
                b.foot(w, h),
                score=b.score,
                prior=tracker.starts.get(b.id),
                width=(b.xyxy[2] - b.xyxy[0]) / w if resize_guard else None,
            ):
                if trace is not None and event.kind in ("entry", "exit"):
                    trace.setdefault("transitions", []).append((b.id, f, event.kind))
                if event.kind == "presence":
                    pred.append((b.id, f))
    if trace is not None:
        trace.update(pairs=pairs, predictions=pred)
    result = assess(refs, pred, pairs, fps=fps, trace=trace)
    return dict(
        events=result["metrics"],
        detector=scores(matched, accepted, truth),
        tracked=scores(sum(map(len, pairs.values())), tracked, truth),
        switches=switches,
        visits=result["visits"],
        extra=result["extra_seconds"],
    )


def load_scene(scene):
    fps = (RATES | FOLLOWUP)[scene]
    archive, _, video = paths(scene)
    if digest(archive) != HASHES[archive.name] or digest(video) != HASHES[video.name]:
        raise ValueError("Unexpected source")
    data = json.loads((OUT / (scene + ".json")).read_text())
    if (
        data["video"] != HASHES[video.name]
        or data["fps"] != fps
        or data["model"] != MODEL_SHA
        or tuple(data["region"]) != REGION
        or len(data["records"]) != 75
    ):
        raise ValueError("Wrong inference cache")
    labels, _ = read(scene, data["width"], data["height"], fps * 15, fps)
    refs = references(labels, data["width"], fps)
    return data, labels, refs


def main():
    scenes = {}
    modes = ["off", "adaptive", "crop", "both"]
    for scene in RATES:
        data, labels, refs = load_scene(scene)
        scenes[scene] = dict(
            refs=refs, runs={m: score(data, labels, refs, m) for m in modes}
        )
        print(
            scene,
            len(refs),
            [
                (k, v["events"]["tp"], v["events"]["fp"])
                for k, v in scenes[scene]["runs"].items()
            ],
            flush=True,
        )
    summary = {}
    for mode in modes:
        rows = [s["runs"][mode] for s in scenes.values()]
        summary[mode] = dict(switches=sum(r["switches"] for r in rows))
        for metric in ["detector", "tracked", "events"]:
            tp, fp, fn = [sum(r[metric][k] for r in rows) for k in ("tp", "fp", "fn")]
            summary[mode][metric] = scores(tp, tp + fp, tp + fn)
        print(mode, summary[mode]["events"])
    (OUT / "scores.json").write_text(
        json.dumps(dict(summary=summary, scenes=scenes), indent=2)
    )
    with (OUT / "comparison.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "scene",
                "mode",
                "reference_visits",
                "matched",
                "extra",
                "missed",
                "precision",
                "recall",
                "f1",
                "id_switches",
                "detector_precision",
                "detector_recall",
            ]
        )
        for scene, runs in [(k, v["runs"]) for k, v in scenes.items()] + [
            ("pooled", summary)
        ]:
            for mode, row in runs.items():
                e = row["events"]
                writer.writerow(
                    [
                        scene,
                        mode,
                        e["tp"] + e["fn"],
                        e["tp"],
                        e["fp"],
                        e["fn"],
                        e["precision"],
                        e["recall"],
                        e["f1"],
                        row["switches"],
                        row["detector"]["precision"],
                        row["detector"]["recall"],
                    ]
                )


if __name__ == "__main__":
    main()
