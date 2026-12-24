"""Compare local checkpoints on disjoint CAVIAR development windows."""

import json
from collections import Counter
from itertools import islice
from time import perf_counter
from xml.etree import ElementTree

import cv2

from scripts.assets13 import MODELS
from scripts.mot_long13 import MODEL_SHA, Box, ByteTracker, pair_boxes, scores
from scripts.screen13 import DATA, DEST, ROOT, YoloX, defaults, digest, frames

WINDOWS = {
    "ref-Browse1": ("ref-br1gt", 250),
    "ref-Browse2": ("ref-br2gt", 200),
    "ref-Walk1": ("ref-wk1gt", 400),
    "extra/TwoEnterShop1front": ("extra/f2es1gt", 150),
    "extra/TwoEnterShop1cor": ("extra/c2es1gt", 150),
}
OUT = DEST / "window13"
MODELS_SHA = {"yolox": MODEL_SHA, **{m: v[1] for m, v in MODELS.items()}}


def load(name):
    label, start = WINDOWS[name]
    src = DATA / (name + ".mpg")
    xml = DATA / (label + ".xml")
    labels = {}
    for frame in ElementTree.parse(xml).findall("frame"):
        i = int(frame.get("number"))
        if i in range(start, start + 100, 5):
            labels[i] = {}
            for obj in frame.findall("objectlist/object"):
                x, y, w, h = (
                    float(obj.find("box").get(k)) for k in ("xc", "yc", "w", "h")
                )
                labels[i][obj.get("id")] = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    samples = []
    for i, (t, img) in enumerate(islice(frames(src), start, start + 100, 5)):
        index = start + 5 * i
        if img.shape[:2] != (288, 384) or (
            samples and abs(t - samples[0][0] - i / 5) > 0.041
        ):
            raise ValueError((name, index, t, img.shape))
        samples.append((t, img, labels[index]))
    if len(samples) != 20:
        raise ValueError(name)
    return dict(video=digest(src), xml=digest(xml), start=start), samples


def restore(coords, turn):
    """Undo a quarter turn for half-open detector rectangles at 384 by 288."""
    x, y, r, b = coords
    if turn == "cw":
        return y, 288 - r, b, 288 - x
    if turn == "ccw":
        return 384 - b, x, 384 - y, r
    if turn:
        raise ValueError(turn)
    return coords


def extract(model, scenes, turn="", *, zone_replay=False):
    cfg = defaults().model_copy(
        update=dict(
            model=f"weights/{model}.onnx",
            resolution=640,
            inference_threads=1,
            confidence=0.45,
        )
    )
    sha = digest(ROOT / cfg.model)
    if sha != MODELS_SHA[model]:
        raise ValueError(model)
    dest = OUT / (model + turn + ("-zones" if zone_replay else "") + ".json")
    meta = dict(
        model=sha,
        inputs={s: v[0] for s, v in scenes.items()},
        step=1 if zone_replay else 5,
        resolution=640,
    )
    if turn:
        meta["turn"] = turn
    if dest.exists():
        cache = json.loads(dest.read_text())
        if cache["meta"] != meta:
            raise ValueError("Incompatible cache")
        return cache
    detector = YoloX(cfg)
    boxes = {}
    start = perf_counter()
    for s, (_, samples) in scenes.items():
        boxes[s] = []
        for _, img, _ in samples:
            if turn:
                img = cv2.rotate(
                    img,
                    {
                        "cw": cv2.ROTATE_90_CLOCKWISE,
                        "ccw": cv2.ROTATE_90_COUNTERCLOCKWISE,
                    }[turn],
                )
            boxes[s].append(
                [
                    (restore(b.xyxy, turn), b.score)
                    for b in detector.analyze(img, tracking=True)[0]
                ]
            )
    result = dict(meta=meta, boxes=boxes, seconds=perf_counter() - start)
    path = dest.with_suffix(".tmp")
    path.write_text(json.dumps(result))
    path.replace(dest)
    return result


def measure(samples, predictions, confidence=0.45):
    cfg = defaults()
    tracker = ByteTracker(
        confidence, buffer=cfg.track_buffer, overlap=cfg.track_overlap
    )
    counts = Counter()
    last = {}
    for (t, _, truth), row in zip(samples, predictions, strict=True):
        boxes = [Box(tuple(coords), score) for coords, score in row]
        accepted = [b for b in boxes if b.score >= confidence]
        tracked = tracker.update(boxes, 384, 288, t)
        detected = pair_boxes(truth, accepted)
        linked = pair_boxes(truth, tracked)
        counts.update(
            truth=len(truth),
            predicted=len(accepted),
            matched=len(detected),
            tracks=len(tracked),
            linked=len(linked),
        )
        for key, (_, y, _, bottom) in truth.items():
            size = "small" if bottom - y < 40 else "larger"
            counts[size] += 1
            counts[size + "_matched"] += int(key in detected)
            counts[size + "_linked"] += int(key in linked)
        for key, track in linked.items():
            counts["switches"] += int(key in last and last[key] != track)
            last[key] = track
    return counts


def summarize(c):
    return dict(
        raw=scores(c["matched"], c["predicted"], c["truth"]),
        tracked=scores(c["linked"], c["tracks"], c["truth"]),
        counts=c,
    )


def compare(scenes):
    report = {}
    for model in MODELS_SHA:
        cache = extract(model, scenes)
        report[model] = {}
        for conf in [0.45, 0.25]:
            rows = {
                s: measure(samples, cache["boxes"][s], conf)
                for s, (_, samples) in scenes.items()
            }
            pooled = summarize(sum(rows.values(), Counter()))
            report[model][str(conf)] = dict(
                pooled=pooled,
                scenes={s: summarize(c) for s, c in rows.items()},
                seconds=cache["seconds"],
            )
            print(model, conf, pooled["counts"], round(cache["seconds"], 2), flush=True)
    (OUT / "comparison.json").write_text(json.dumps(report, indent=2))


def orientation():
    scenes = {s: load(s) for s in WINDOWS}
    report = {}
    for turn in ["", "cw", "ccw"]:
        subset = {s: v for s, v in scenes.items() if s.startswith("ref-")}
        cache = extract("yolox", subset if turn else scenes, turn)
        rows = {
            s: measure(samples, cache["boxes"][s]) for s, (_, samples) in subset.items()
        }
        report[turn or "original"] = dict(
            scenes=rows, pooled=summarize(sum(rows.values(), Counter()))
        )
        print(turn, report[turn or "original"]["pooled"], flush=True)
    (OUT / "orientation.json").write_text(json.dumps(report, indent=2))


def regression(guard=False):
    """Replay the separate original CAVIAR event windows with common settings."""
    from scripts.compare13 import inputs, score

    rows = inputs()
    cfg = defaults()
    results = {}
    for model in MODELS_SHA:
        result = score(
            rows,
            model,
            confidence=0.45,
            buffer=cfg.track_buffer,
            overlap=cfg.track_overlap,
            coverage=cfg.dwell_coverage,
            edge_support=True,
            timing=True,
            resize_guard=guard,
        )
        results[model] = result
        print(
            model,
            result["development"]["metrics"],
            result["validation"]["metrics"],
            flush=True,
        )
    (OUT / ("guard.json" if guard else "regression.json")).write_text(
        json.dumps(results, indent=2)
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--regression", action="store_true")
    modes.add_argument("--guard", action="store_true")
    modes.add_argument("--orientation", action="store_true")
    cv2.setNumThreads(1)
    OUT.mkdir(exist_ok=True)
    args = parser.parse_args()
    if args.orientation:
        orientation()
    elif args.regression or args.guard:
        regression(args.guard)
    else:
        compare({s: load(s) for s in WINDOWS})
