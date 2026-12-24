"""5 Hz development replay with separate validation. No live settings changed."""

import json
from collections import Counter
from statistics import mean

from scripts.focus13 import (
    OUT,
    LENGTH,
    REGION,
    HASHES,
    MODEL_SHA,
    read_scene,
    defaults,
    ByteTracker,
)
from scripts.holdout13 import score
from scripts.mot_long13 import visits, scores
from backend.app.vision.focus import TrackFusion, overlap
from scripts.mot_long13 import Spatial, ZONES
from dataclasses import replace


class Agreement(TrackFusion):
    def primary(self, full, focused, w, h, t, *, sampled):
        inputs = super().primary(full, focused, w, h, t, sampled=sampled)
        for i, (b, c) in enumerate(zip(full, focused)):
            if (
                sampled
                and 0.25 <= b.score < self.confidence
                and c.score >= 0.65
                and overlap(b, c) >= 0.65
            ):
                inputs[i] = replace(b, adaptive=True)
        return inputs


class CropFusion(TrackFusion):
    """Experimental sparse replay only. Keep full-frame boxes wherever possible."""

    def primary(self, full, focused, w, h, t, *, sampled):
        inputs = super().primary(full, focused, w, h, t, sampled=sampled)
        if sampled:
            for b in focused[len(full) :]:
                if (
                    not b.recovery_only
                    and b.score >= max(0.65, self.confidence)
                    and all(overlap(b, a) < 0.3 for a in inputs)
                ):
                    inputs.append(b)
        return inputs


def development(scene):
    labels, rows = read_scene(scene)
    crops = json.loads((OUT / f"focus-{scene}.json").read_text())
    if (crops["model"], crops["video"], tuple(crops["region"]), crops["step"]) != (
        MODEL_SHA,
        HASHES[scene + ".mp4"],
        REGION,
        6,
    ):
        raise ValueError("Incorrect focus cache")
    data = dict(
        width=960,
        height=540,
        fps=30,
        records=list(zip(rows[::6], crops["crops"], strict=True)),
    )
    return data, labels, visits(labels)


def diagnose(result, trace, labels, refs, fps, width):
    counts = Counter()
    result["misses"] = []
    for visit, (key, end) in zip(result["visits"], refs, strict=True):
        v = visit.copy()
        if v["matched"]:
            continue
        v.update(label=key, end_frame=end)
        result["misses"].append(v)
        for stage in ("accepted", "available"):
            v[stage] = sum(
                key in hits
                for i, hits in trace[stage].items()
                if end - 2 * fps <= i <= end
            )
        if 2 * v["supported"] < v["samples"]:
            counts["weak"] += 1
            if 2 * v["accepted"] >= v["samples"]:
                counts["weak_with_accepted"] += 1
            elif 2 * v["available"] >= v["samples"]:
                counts["weak_with_proposals"] += 1
            else:
                counts["weak_sparse"] += 1
        elif 2 * v["best_track_samples"] < v["samples"]:
            counts["split"] += 1
        else:
            counts["supported_miss"] += 1
    last = {}
    for f, pairs in trace["pairs"].items():
        for key, track in pairs.items():
            if key in last and last[key][1] != track:
                counts["after_gap" if f - last[key][0] > fps // 5 else "adjacent"] += 1
            last[key] = f, track
    seen = set()
    for track, f in trace["predictions"]:
        support = Counter(
            key
            for i, p in trace["pairs"].items()
            if f - 2 * fps <= i <= f
            for key, v in p.items()
            if v == track
        )
        if not support:
            continue
        key, n = support.most_common(1)[0]
        if n < 6:
            continue
        for k, end in reversed(refs):
            if key != k or end > f + fps / 2:
                continue
            if all(
                key in labels[i]
                and 0.3 < (labels[i][key][0] + labels[i][key][2]) / (2 * width) < 0.7
                for i in range(end + 1, f + 1)
            ):
                if (key, end) in seen:
                    counts["repeat"] += 1
                elif f > end + fps / 2:
                    counts["first_late"] += 1
                seen.add((key, end))
            break
    return counts


def run(
    name,
    scenes,
    *,
    association=0.45,
    overlap=None,
    activation=0.45,
    buffer=None,
    crop=False,
    agreement=False,
    window=0.1,
):
    cfg = defaults()
    rows = []
    counts = Counter()
    for scene, (data, labels, refs) in scenes.items():
        tracker = ByteTracker(
            0.45,
            buffer=buffer or cfg.track_buffer,
            overlap=overlap or cfg.track_overlap,
            timing=True,
            prior_window=window,
        )
        tracker.engine.high_conf_det_threshold = association
        tracker.engine.track_activation_threshold = activation
        trace = {}
        fusion = (
            CropFusion(buffer or cfg.track_buffer, occlusion=True) if crop else None
        )
        if agreement:
            fusion = Agreement(buffer or cfg.track_buffer, occlusion=True)
        engine = Spatial(
            ZONES,
            min_coverage=cfg.dwell_coverage,
            edge_support=True,
            prior_window=window,
        )
        r = score(
            data,
            labels,
            refs,
            "crop",
            tracker=tracker,
            trace=trace,
            fusion=fusion,
            engine=engine,
        )
        counts.update(diagnose(r, trace, labels, refs, data["fps"], data["width"]))
        rows.append(r)
    tp, fp, fn = [sum(r["events"][k] for r in rows) for k in ("tp", "fp", "fn")]
    metrics = scores(tp, tp + fp, tp + fn)
    mae = mean(
        abs(v["seconds"] - v["observed"])
        for r in rows
        for v in r["visits"]
        if v["matched"]
    )
    switches = sum(r["switches"] for r in rows)
    print(
        name,
        tp,
        fp,
        fn,
        round(metrics["f1"], 4),
        switches,
        dict(counts),
        round(mae, 3),
        flush=True,
    )
    return dict(
        events=metrics,
        switches=switches,
        diagnostics=counts,
        mae=mae,
        scenes=dict(zip(scenes, rows)),
    )


def validate():
    """Frozen single candidate compared with the preserved crop baseline."""
    from scripts.holdout13 import RATES, load_scene, OUT as dest

    scenes = {s: load_scene(s) for s in RATES}
    baseline = run("baseline", scenes)
    previous = json.loads((dest / "scores.json").read_text())
    for scene, row in baseline["scenes"].items():
        original = previous["scenes"][scene]["runs"]["crop"]
        comparable = {k: v for k, v in row.items() if k != "misses"}
        if original != comparable:
            raise ValueError("Baseline changed")
    candidate = run("timed_long", scenes, window=0.2, buffer=30)
    (dest / "association13.json").write_text(
        json.dumps(dict(baseline=baseline, timed_long=candidate), indent=2)
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true")
    if parser.parse_args().validate:
        validate()
        raise SystemExit
    scenes = {s: development(s) for s in LENGTH}
    configs = {
        "baseline": {},
        "associate": dict(association=0.25),
        "earlier": dict(association=0.30, activation=0.30),
        "strict": dict(overlap=0.30),
        "short": dict(buffer=10),
    }
    configs.update(
        crop_seed=dict(crop=True),
        crop_assoc=dict(crop=True, association=0.25),
        long_buffer=dict(buffer=30),
        crop_long=dict(crop=True, buffer=30),
    )
    configs.update(
        timing=dict(window=0.2),
        timed_long=dict(window=0.2, buffer=30),
        agreement=dict(agreement=True),
        paired=dict(agreement=True, window=0.2, buffer=30),
    )
    results = {name: run(name, scenes, **params) for name, params in configs.items()}
    (OUT / "association13.json").write_text(json.dumps(results, indent=2))
