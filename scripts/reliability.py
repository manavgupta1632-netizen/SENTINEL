"""Frozen V1.0 replay. Store detections only under ignored reports/."""

import json
import hashlib
import time
import sys
from xml.etree import ElementTree
import cv2
import psutil
from scripts.cctv import ROOT, DATA, frames, Zone, Spatial
from scripts.more_cctv import CASES
from scripts.lobby_check import CHECKS
from backend.app.vision.detection import YoloX, Box
from backend.app.vision.tracking import ByteTracker
from backend.app.core.settings import defaults
from backend.app.services.evaluation import event_metrics, box_metrics

OUT = ROOT / "reports/reliability"
OUT.mkdir(exist_ok=True, parents=True)
FROZEN = OUT / "baseline.json"


def freeze():
    rows = {}
    for name in [name for name, case in CASES.items() if case[1]] + [
        x + "-additional" for x in CHECKS
    ]:
        extra = name in CASES
        clip = DATA / "extra" / (name + ("-test" if extra else "") + ".mp4")
        result = json.loads(
            (
                ROOT / "reports" / ("extra" if extra else "fence") / (name + ".json")
            ).read_text()
        )
        if extra:
            result["zones"] = json.loads(clip.with_suffix(".json").read_text())["zones"]
        rows[name] = dict(
            result, path=clip.name, hash=hashlib.sha256(clip.read_bytes()).hexdigest()
        )
    with FROZEN.open("x") as f:
        json.dump(rows, f, indent=2)


def extract(rows, model):
    if model == "hog":
        hog = cv2.HOGDescriptor()
        hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

        def predict(im):
            boxes, scores = hog.detectMultiScale(im, winStride=(8, 8), scale=1.05)
            return [
                Box((int(x), int(y), int(x + w), int(y + h)), 1.0)
                for x, y, w, h in boxes
            ]
    else:
        y = YoloX(defaults())

        def predict(im):
            return y.analyze(im, tracking=True)[0]

    for name, row in rows.items():
        clip = DATA / "extra" / row["path"]
        assert hashlib.sha256(clip.read_bytes()).hexdigest() == row["hash"]
        dest = OUT / (model + "-" + name + ".json")
        if dest.exists():
            continue
        records = []
        proc = psutil.Process()
        peak = 0
        elapsed = 0
        for t, im in frames(clip):
            start = time.perf_counter()
            boxes = predict(im)
            elapsed += time.perf_counter() - start
            peak = max(peak, proc.memory_info().rss)
            records.append([t, [[b.xyxy, b.score] for b in boxes]])
        assert len(records) == row["frames"]
        dest.write_text(
            json.dumps(
                dict(frames=records, seconds=elapsed, peak=peak, hash=row["hash"])
            )
        )
        print(model, name, len(records), round(elapsed, 2), flush=True)


def flatten(name, events):
    return [dict(scene=name, zone=z, kind=k, time=t) for z, k, t in events]


def annotations(name, length):
    if name in CASES:
        source = DATA / "extra" / (CASES[name][1] + ".xml")
        offset = 0
    else:
        label, offset, _, _ = CHECKS[name.removesuffix("-additional")]
        source = DATA / (label + ".xml")
    for frame in ElementTree.parse(source).findall("frame"):
        i = int(frame.get("number")) - offset
        if 0 <= i < length:
            for obj in frame.findall("objectlist/object"):
                x, y, w, h = (
                    float(obj.find("box").get(k)) for k in ("xc", "yc", "w", "h")
                )
                yield (
                    name,
                    i,
                    "person",
                    (x - w / 2, y - h / 2, x + w / 2, y + h / 2),
                    obj.get("id"),
                    1.0,
                )


def compare(rows, model, confidence):
    truth = []
    objects = []
    nominal = []
    ref = []
    pred = []
    elapsed = 0
    peak = 0
    count = 0
    traces = {}
    for name, row in rows.items():
        ref.extend(flatten(name, row["reference"]))
        if model == "baseline":
            pred.extend(flatten(name, row["observed"]))
            continue
        data = json.loads((OUT / (model + "-" + name + ".json")).read_text())
        assert data["hash"] == row["hash"]
        elapsed += data["seconds"]
        peak = max(peak, data["peak"])
        count += len(data["frames"])
        tracker = ByteTracker(confidence)
        engine = Spatial([Zone.model_validate(z) for z in row["zones"]], movement=True)
        fixed = ByteTracker(confidence)
        truth.extend(annotations(name, row["frames"]))
        trace = []
        for i, (t, raw) in enumerate(data["frames"]):
            tracked = tracker.update(
                [Box(tuple(b), s) for b, s in raw], 384, 288, timestamp=t
            )
            legacy = fixed.update([Box(tuple(b), s) for b, s in raw], 384, 288)
            for boxes, dest in ((tracked, objects), (legacy, nominal)):
                dest.extend((name, i, "person", b.xyxy, b.id, b.score) for b in boxes)
            engine.expire(t)
            positions = []
            for b in tracked:
                p = b.foot(384, 288)
                events = engine.update(b.id, t, p)
                pred.extend(
                    flatten(name, [(e.zone, e.kind, round(t, 2)) for e in events])
                )
                positions.append(
                    [
                        b.id,
                        b.score,
                        p,
                        [
                            (
                                z.name,
                                g.side(p),
                                v.start
                                if (v := engine.states.get((b.id, z.name)))
                                else None,
                            )
                            for z, g in engine.regions
                        ],
                    ]
                )
            trace.append([round(t, 3), positions])
        traces[name] = trace
    summary = event_metrics(ref, pred, None)
    summary.update(
        presence=event_metrics(
            [x for x in ref if x["kind"] == "presence"],
            [x for x in pred if x["kind"] == "presence"],
            None,
        )
    )
    if elapsed:
        summary.update(inference_fps=count / elapsed, peak_mb=peak / 1048576)
    if truth:
        summary["tracked_boxes"] = box_metrics(truth, objects)
        summary["nominal_clock"] = box_metrics(truth, nominal)
    print(model, confidence, summary["tp"], summary["fp"], summary["fn"], flush=True)
    (OUT / f"v11-{model}-{confidence}-result.json").write_text(
        json.dumps(dict(summary=summary, events=pred, traces=traces), indent=None)
    )


if __name__ == "__main__":
    if not FROZEN.exists():
        freeze()
    rows = json.loads(FROZEN.read_text())
    for model in sys.argv[1:] or ["baseline", "hog", "yolox"]:
        if model != "baseline":
            extract(rows, model)
        for confidence in [0.45, 0.35, 0.25] if model == "yolox" else [0.45]:
            compare(rows, model, confidence)
