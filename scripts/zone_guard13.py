"""Check paired zone-rule outputs on MOT boxes, with and without tracking error."""

import json
from collections import Counter
from scripts.holdout13 import (
    RATES,
    load_scene,
    Spatial,
    ZONES,
    Box,
    ByteTracker,
    Focus,
    TrackFusion,
    REGION,
    defaults,
    pair_boxes,
    OUT,
)


def compare(scene):
    data, labels, _ = load_scene(scene)
    w, h, fps = data["width"], data["height"], data["fps"]
    cfg = defaults().model_copy(
        update=dict(focus_mode="crop", focus_region=REGION, confidence=0.45)
    )
    focus = Focus.from_config(cfg)
    fusion = TrackFusion(cfg.track_buffer, cfg.confidence, occlusion=True)
    tracker = ByteTracker(
        0.45, buffer=cfg.track_buffer, overlap=cfg.track_overlap, timing=True
    )
    engines = {
        k: [
            Spatial(ZONES, min_coverage=cfg.dwell_coverage, edge_support=True)
            for _ in range(2)
        ]
        for k in ("labels", "tracked")
    }
    events = {k: [[], []] for k in engines}
    for i, (full, crop) in enumerate(data["records"]):
        f = i * (fps // 5)
        t = f / fps
        raw = [Box(tuple(x), s) for x, s in full]
        extra = [Box(tuple(x), s) for x, s in crop]
        boxes = focus.merge(raw, extra, w, h, t)
        linked = fusion.track(tracker, raw, boxes, w, h, t, sampled=True)
        pairs = {v: k for k, v in pair_boxes(labels[f], linked).items()}
        for source, seq in [
            ("labels", [Box(x, 1, k) for k, x in labels[f].items()]),
            ("tracked", linked),
        ]:
            for guard, engine in enumerate(engines[source]):
                engine.expire(t)
                for b in seq:
                    prior = tracker.starts.get(b.id) if source == "tracked" else None
                    for e in engine.update(
                        b.id,
                        t,
                        b.foot(w, h),
                        score=b.score,
                        prior=prior,
                        width=(b.xyxy[2] - b.xyxy[0]) / w if guard else None,
                    ):
                        events[source][guard].append(
                            (
                                b.id,
                                f,
                                e.kind,
                                pairs.get(b.id) if source == "tracked" else b.id,
                            )
                        )
    return events


if __name__ == "__main__":
    results = {s: compare(s) for s in RATES}
    for source in ("labels", "tracked"):
        for mode in (0, 1):
            print(
                source,
                mode,
                Counter(
                    e[2] for scene in results.values() for e in scene[source][mode]
                ),
            )
        for s, scene in results.items():
            a, b = scene[source]
            print(
                s,
                source,
                "removed",
                list(set(a) - set(b))[:12],
                "added",
                list(set(b) - set(a))[:12],
            )
    (OUT / "zone_guard.json").write_text(json.dumps(results, indent=2))
