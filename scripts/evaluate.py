"""Evaluate both operating points against the identical fixed scene list."""

from pathlib import Path
import math
import json
import sys
import hashlib
import time
import psutil
from backend.app.core.settings import ROOT, defaults
from backend.app.services.video import frames, demo
from backend.app.vision.detection import YoloX
from backend.app.vision.focus import Focus, TrackFusion
from backend.app.vision.tracking import ByteTracker, Trails
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
from backend.app.services.evaluation import box_metrics, event_metrics
from backend.app.database.store import Store
from tempfile import TemporaryDirectory
from dataclasses import asdict
import cv2
from backend.app.services.output import Writer


def evaluate(scenes, config):
    detector = YoloX(config)
    truth, pred, events, observed, associated = [], [], [], [], []
    duration = 0
    count = 0
    peak = 0
    proc = psutil.Process()
    start = time.perf_counter()
    for row in scenes:
        scene = row["scene"]
        focus = Focus.from_config(config)
        fusion = TrackFusion(
            config.track_buffer, config.confidence, occlusion=focus.occlusion
        )
        tracker = ByteTracker(
            config.confidence,
            overlap=config.track_overlap,
            buffer=config.track_buffer,
            timing=True,
        )
        trails = Trails()
        engine = Spatial(
            [Zone.model_validate(z) for z in row.get("zones", [])],
            movement=config.movement,
            min_coverage=config.dwell_coverage,
            edge_support=True,
        )
        for b in row.get("boxes", []):
            truth.append((scene, b["frame"], "person", b["xyxy"], b.get("track"), 1.0))
        for e in row.get("events", []):
            events.append(dict(e, scene=scene))
        duration += row.get("duration", 0)
        for i, (t, image) in enumerate(frames(Path(row["path"]))):
            count += 1
            h, w = image.shape[:2]
            raw = detector.analyze(image, tracking=True)[0]
            boxes = focus.apply(detector, image, raw, t)
            tracked = (
                fusion.track(tracker, raw, boxes, w, h, t, sampled=focus.last_crop == t)
                if config.focus_mode != "off"
                else tracker.update(raw, w, h, timestamp=t)
            )
            engine.expire(t)
            for b in boxes:
                if b.recovery_only or (
                    b.score < config.confidence and not (b.adaptive or b.corroborated)
                ):
                    continue
                pred.append((scene, i, "person", b.xyxy, None, b.score))
            for b in tracked:
                associated.append((scene, i, "person", b.xyxy, b.id, b.score))
                trails.push(b, w, h, t)
                obs = engine.update(
                    b.id,
                    t,
                    b.foot(w, h),
                    score=b.score,
                    prior=tracker.starts.get(b.id),
                    width=(b.xyxy[2] - b.xyxy[0]) / w
                    if config.zone_resize_guard
                    else None,
                )
                observed.extend(dict(asdict(e), scene=scene) for e in obs)
            trails.pixels(w, h, t)
            peak = max(peak, proc.memory_info().rss / 1048576)
    elapsed = time.perf_counter() - start
    return dict(
        confidence=config.confidence,
        zone_resize_guard=config.zone_resize_guard,
        focus_mode=config.focus_mode,
        focus_region=config.focus_region,
        track_overlap=config.track_overlap,
        dwell_coverage=config.dwell_coverage,
        resolution=config.resolution,
        frames=count,
        boxes=len(pred),
        fps=count / elapsed,
        mean_ms=elapsed * 1000 / count,
        peak_mib=peak,
        gpu=None,
        person=box_metrics(truth, pred) if all("boxes" in s for s in scenes) else None,
        tracked=box_metrics(truth, associated)
        if all("boxes" in s for s in scenes)
        else None,
        events=event_metrics(events, observed, duration)
        if all("events" in s and s.get("duration", 0) > 0 for s in scenes)
        else None,
    )


def split(rows):
    ids = [s["scene"] for s in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Use disjoint scene IDs")
    test = [s for s in rows if s["split"] == "test"]
    if not test:
        raise ValueError("Missing held-out split")
    groups = {}
    contents = {}
    for row in rows:
        subset = row["split"]
        if subset not in ("train", "validation", "test"):
            raise ValueError("Use train, validation or test")
        group = row.get("group", row["scene"])
        if (
            not isinstance(group, str)
            or not group.strip()
            or groups.setdefault(group, subset) != subset
        ):
            raise ValueError("Recording groups cannot overlap splits")
        path = (ROOT / row["path"]).resolve()
        if not path.is_file():
            raise ValueError(f"Missing local recording for {row['scene']}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest in contents:
            raise ValueError("Duplicate recording content")
        contents[digest] = row["scene"]
        row["path"] = str(path)
        zones = [Zone.model_validate(z).name for z in row.get("zones", [])]
        if len(zones) != len(set(zones)):
            raise ValueError("Duplicate zone")
        if "events" in row:
            duration = row.get("duration", 0)
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError("Labelled events require positive duration")
            for event in row["events"]:
                if (
                    event["zone"] not in zones
                    or not 0 <= event["time"] <= duration
                    or not event["kind"].strip()
                ):
                    raise ValueError("Invalid event label")
        for b in row.get("boxes", []):
            x, y, r, d = b["xyxy"]
            if not (
                0 <= x < r
                and 0 <= y < d
                and math.isfinite(r + d)
                and isinstance(b["frame"], int)
                and b["frame"] >= 0
            ):
                raise ValueError("Invalid person box")
    return test


def main():
    with TemporaryDirectory() as folder:
        if len(sys.argv) > 1:
            path = Path(sys.argv[1])
            scenes = split(json.loads(path.read_text(encoding="utf8")))
            name = "held-out"
        else:
            p = Path(folder) / "smoke.mp4"
            image = ROOT / "datasets/basketball1.png"
            if image.exists():
                name = "repeated OpenCV still"
                out = Writer(p)
                for i in range(12):
                    out.add(i / 10, cv2.imread(str(image)))
                out.close()
            else:
                name = "synthetic grid (real inference)"
                demo(p)
            scenes = [dict(scene="smoke", path=p)]
        c = defaults()
        model = hashlib.sha256((ROOT / c.model).read_bytes()).hexdigest()
        report = dict(
            source=name,
            model=model,
            scenes=len(scenes),
            runs=[
                evaluate(scenes, c.model_copy(update=dict(resolution=r)))
                for r in (480, 640)
            ],
        )
        data = json.dumps(report, indent=2)
        print(data)
        (
            ROOT
            / "reports"
            / ("comparison.json" if name == "held-out" else "smoke.json")
        ).write_text(data)
        if name == "held-out":
            db = Store(ROOT, recover=False)
            db.write("insert or ignore into models values(:m,:p)", m=model, p=c.model)
            db.write(
                "insert into evaluations(model,report,created) values(:m,:r,:t)",
                m=model,
                r=data,
                t=time.time(),
            )
            db.engine.dispose()


if __name__ == "__main__":
    main()
