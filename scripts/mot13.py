"""Bounded MOT17 development check. Uses only local public clips and labels."""

from collections import defaultdict
import csv
from itertools import islice
import json
from zipfile import ZipFile
import cv2
from backend.app.core.settings import ROOT, defaults
from backend.app.services.video import frames, container_for
from backend.app.vision.detection import YoloX
from backend.app.vision.tracking import ByteTracker
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
from backend.app.services.evaluation import box_metrics, audit_events, scores
from scripts.screen13 import digest
from scripts.assets13 import MODELS
from backend.app.vision.objects import MODEL_SHA

DATA = ROOT / "datasets/mot17"
OUT = ROOT / "reports/v13/mot17"
HASHES = {
    "02.mp4": "d560bc50e1942d5c7335c937c8ac513aa87bb41ea51ae21fa02f661151d5a066",
    "04.mp4": "ab0d2fc03bce5e112abe9a173de7a2d70b39875c0af3eca49d6160c6e317e495",
    "MOT17Labels.zip": "0aa79322e91583369f42f17c4d79a0b145380d8732487bba59272048dc82b2b9",
}
N = 90
ZONES = [
    Zone(name="Midline", kind="line", points=[(0.5, 0), (0.5, 1)]),
    Zone(
        name="Center",
        kind="zone",
        points=[(0.3, 0), (0.7, 0), (0.7, 1), (0.3, 1)],
        dwell=2,
    ),
]


def summarize(results):
    """Pool counts across clips, without averaging percentages or matching across scenes."""
    summary = {}
    for model in ("yolox", "yolo11s"):
        runs = [results[f"{model}-{s}"] for s in ("02", "04")]

        def pool(values):
            matched = sum(v["tp"] for v in values)
            return scores(
                matched,
                matched + sum(v["fp"] for v in values),
                matched + sum(v["fn"] for v in values),
            )

        kinds = {}
        cases = [c for r in runs for c in r["derived"]["cases"]]
        for kind in sorted({c["kind"] for c in cases}):
            group = [c for c in cases if c["kind"] == kind]
            kinds[kind] = scores(
                sum(c["status"] == "matched" for c in group),
                sum(c["actual"] is not None for c in group),
                sum(c["expected"] is not None for c in group),
            )
        summary[model] = {
            "person": pool([r["raw"] for r in runs]),
            "tracked": pool([r["tracked"] for r in runs]),
            "derived_events": pool([r["derived"]["metrics"] for r in runs]),
            "by_kind": kinds,
        }
    return summary


def write_summary(results):
    (OUT / "summary.json").write_text(
        json.dumps(
            dict(
                independent_event_labels=False,
                frames_per_scene=N,
                confidence=0.45,
                results=summarize(results),
            ),
            indent=2,
        )
    )


def labelled(scene, lines, limit=N):
    for row in csv.reader(lines):
        frame, track, x, y, w, h, active, kind = map(int, row[:8])
        if active != 1 or kind != 1 or not 1 <= frame <= limit:
            continue
        # MOT uses one-based pixel coordinates. Clip partial boxes to the video.
        l, t = max(0, x - 1) / 2, max(0, y - 1) / 2
        r, b = min(1920, x - 1 + w) / 2, min(1080, y - 1 + h) / 2
        if r > l and b > t:
            yield scene, frame - 1, "person", (l, t, r, b), track, 1.0


def infer(model, scene, detector, sha):
    dst = OUT / f"{model}-{scene}.json"
    if dst.exists():
        record = json.loads(dst.read_text())
        if (
            record["model"] == sha
            and record["video"] == HASHES[scene + ".mp4"]
            and len(record["boxes"]) == N
        ):
            return record["boxes"]
        raise ValueError("Incompatible cache")
    path = DATA / (scene + ".mp4")
    with container_for(path) as media:
        stream = media.streams.video[0]
        if (stream.width, stream.height, stream.average_rate, stream.frames) != (
            960,
            540,
            30,
            600 if scene == "02" else 1050,
        ):
            raise ValueError("Unexpected MOT17 preview format")
    boxes = []
    for i, (t, image) in enumerate(islice(frames(path), N)):
        if abs(t - i / 30) > 0.001:
            raise ValueError("Unexpected time grid")
        boxes.append(
            [[b.xyxy, b.score] for b in detector.analyze(image, tracking=True)[0]]
        )
    if len(boxes) != N:
        raise ValueError("Incomplete video")
    dst.write_text(
        json.dumps(dict(model=sha, video=HASHES[scene + ".mp4"], boxes=boxes))
    )
    return boxes


def replay(scene, truth, records):
    from backend.app.vision.detection import Box

    by_frame = defaultdict(list)
    for _, i, _, xy, track, _ in truth:
        by_frame[i].append(Box(xy, 1, track))
    tracker = ByteTracker(0.45)
    raw = []
    tracks = []
    ref = []
    observed = []
    reference = Spatial(ZONES)
    engine = Spatial(ZONES)
    for i, record in enumerate(records):
        t = i / 30
        det = [Box(tuple(xy), s) for xy, s in record]
        raw.extend(
            (scene, i, "person", b.xyxy, None, b.score) for b in det if b.score >= 0.45
        )
        linked = tracker.update(det, 960, 540, timestamp=t)
        tracks.extend((scene, i, "person", b.xyxy, b.id, b.score) for b in linked)
        for rules, boxes, events in [
            (reference, by_frame[i], ref),
            (engine, linked, observed),
        ]:
            rules.expire(t)
            for b in boxes:
                for e in rules.update(b.id, t, b.foot(960, 540), score=b.score):
                    events.append(dict(scene=scene, time=t, kind=e.kind, zone=e.zone))
    return dict(
        raw=box_metrics(truth, raw),
        tracked=box_metrics(truth, tracks),
        derived=audit_events(ref, observed),
    )


def main():
    cv2.setNumThreads(1)
    OUT.mkdir(exist_ok=True, parents=True)
    for file, sha in HASHES.items():
        if digest(DATA / file) != sha:
            raise ValueError(file)
    results = {}
    with ZipFile(DATA / "MOT17Labels.zip") as z:
        for model, sha in [("yolox", MODEL_SHA), ("yolo11s", MODELS["yolo11s"][1])]:
            cfg = defaults().model_copy(
                update=dict(
                    model=f"weights/{model}.onnx",
                    confidence=0.45,
                    resolution=640,
                    inference_threads=1,
                )
            )
            if digest(ROOT / cfg.model) != sha:
                raise ValueError(model)
            detector = YoloX(cfg)
            for scene in ["02", "04"]:
                truth = list(
                    labelled(
                        scene,
                        z.read(f"train/MOT17-{scene}-FRCNN/gt/gt.txt")
                        .decode()
                        .splitlines(),
                    )
                )
                result = replay(scene, truth, infer(model, scene, detector, sha))
                results[f"{model}-{scene}"] = result
                print(
                    model,
                    scene,
                    result["raw"],
                    result["derived"]["metrics"],
                    flush=True,
                )
            del detector
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    write_summary(results)


if __name__ == "__main__":
    main()
