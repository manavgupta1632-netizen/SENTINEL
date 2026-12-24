"""Low-load longitudinal MOT17 development check. No training or upload."""

import json
import argparse
import cv2
from collections import Counter
from zipfile import ZipFile
import numpy as np
from scipy.optimize import linear_sum_assignment
from backend.app.services.evaluation import scores
from backend.app.vision.detection import Box
from backend.app.vision.tracking import ByteTracker
from backend.app.rules.engine import Spatial
from scripts.mot13 import labelled, ZONES
from scripts.mot13 import (
    DATA,
    OUT,
    HASHES,
    N,
    MODEL_SHA,
    digest,
    frames,
    defaults,
    ROOT,
    YoloX,
)

LENGTH = {"02": 600, "04": 1050}
STEP = 6


def sample(scene, detector):
    path = DATA / f"{scene}.mp4"
    sha = HASHES[path.name]
    if digest(path) != sha:
        raise ValueError("Video checksum mismatch")
    target = OUT / f"long-yolox-{scene}.json"
    prefix = OUT / f"yolox-{scene}.json"
    source = target if target.exists() else prefix
    record = json.loads(source.read_text()) if source.exists() else None
    if record:
        if record["model"] != MODEL_SHA or record["video"] != sha:
            raise ValueError("Mismatched cache")
        if source == target:
            if record["step"] != STEP or len(record["boxes"]) != len(
                range(0, LENGTH[scene], STEP)
            ):
                raise ValueError("Invalid sampled cache")
            return record["boxes"]
        if len(record["boxes"]) != N:
            raise ValueError("Truncated prefix")
    boxes = []
    count = 0
    for i, (t, image) in enumerate(frames(path)):
        count += 1
        if abs(t - i / 30) > 0.001 or image.shape[:2] != (540, 960):
            raise ValueError("Unexpected frame alignment")
        if i % STEP:
            continue
        if record and i < N:
            boxes.append(record["boxes"][i])
        else:
            boxes.append(
                [[b.xyxy, b.score] for b in detector.analyze(image, tracking=True)[0]]
            )
    if count != LENGTH[scene]:
        raise ValueError("Incomplete recording")
    temp = target.with_suffix(".tmp")
    temp.write_text(
        json.dumps(dict(video=sha, model=MODEL_SHA, step=STEP, boxes=boxes))
    )
    temp.replace(target)
    return boxes


def complete(scene, detector, sampled):
    """Fill missing frames in bounded chunks. Reuse earlier measurements."""
    video = HASHES[scene + ".mp4"]
    prefix = OUT / f"yolox-{scene}.json"
    old = json.loads(prefix.read_text()) if prefix.exists() else None
    if old and (
        old["video"] != video
        or old["model"] != MODEL_SHA
        or len(old["boxes"]) != N
        or old["boxes"][::STEP] != sampled[: N // STEP]
    ):
        raise ValueError("Different prefix")
    boxes = []
    chunk = 150
    stream = iter(frames(DATA / f"{scene}.mp4"))
    for start in range(0, LENGTH[scene], chunk):
        stop = min(start + chunk, LENGTH[scene])
        path = OUT / f"full-yolox-{scene}-{start}.json"
        stored = json.loads(path.read_text()) if path.exists() else None
        if stored and (
            stored["video"] != video
            or stored["model"] != MODEL_SHA
            or stored["start"] != start
            or len(stored["boxes"]) != stop - start
        ):
            raise ValueError("Mismatched chunk")
        for i in range(start, stop):
            t, image = next(stream)
            if abs(t - i / 30) > 0.001 or image.shape[:2] != (540, 960):
                raise ValueError("Unexpected frame alignment")
            if stored:
                boxes.append(stored["boxes"][i - start])
            elif old and i < N:
                boxes.append(old["boxes"][i])
            elif i % STEP == 0:
                boxes.append(sampled[i // STEP])
            else:
                boxes.append(
                    [
                        [b.xyxy, b.score]
                        for b in detector.analyze(image, tracking=True)[0]
                    ]
                )
        if not stored:
            temp = path.with_suffix(".tmp")
            temp.write_text(
                json.dumps(
                    dict(video=video, model=MODEL_SHA, start=start, boxes=boxes[start:])
                )
            )
            temp.replace(path)
        print(scene, stop, "of", LENGTH[scene], flush=True)
    if boxes[::STEP] != sampled:
        raise ValueError("Sample mismatch")
    return boxes


def collect(full=False):
    cv2.setNumThreads(1)
    OUT.mkdir(exist_ok=True, parents=True)
    cfg = defaults().model_copy(
        update=dict(
            model="weights/yolox.onnx",
            confidence=0.45,
            resolution=640,
            inference_threads=1,
        )
    )
    if digest(ROOT / cfg.model) != MODEL_SHA:
        raise ValueError("Wrong checkpoint")
    detector = YoloX(cfg)
    result = {}
    for scene in LENGTH:
        result[scene] = sample(scene, detector)
        if full:
            result[scene] = complete(scene, detector, result[scene])
        print(scene, len(result[scene]), flush=True)
    return result


def visits(labels, fps=30, width=960):
    """Independent arithmetic reference with no interpolation across gaps."""
    start = {}
    previous = set()
    events = []
    for frame, people in enumerate(labels):
        current = set()
        for key, (left, _, right, _) in people.items():
            if not 0.3 < (left + right) / (2 * width) < 0.7:
                continue
            current.add(key)
            if key not in previous:
                start[key] = frame
            if frame - start[key] == 2 * fps:
                events.append((key, frame))
        previous = current
    return events


def pair_boxes(labels, tracked):
    if not labels or not tracked:
        return {}
    keys = list(labels)
    a = np.asarray(list(labels.values()), dtype=float)[:, None, :]
    b = np.asarray([box.xyxy for box in tracked], dtype=float)
    intersection = np.maximum(
        0, np.minimum(a[..., 2:], b[:, 2:]) - np.maximum(a[..., :2], b[:, :2])
    ).prod(axis=-1)
    union = (
        (a[..., 2:] - a[..., :2]).prod(axis=-1)
        + (b[:, 2:] - b[:, :2]).prod(axis=-1)
        - intersection
    )
    overlaps = intersection / np.maximum(1e-9, union)
    # Maximize the number passing IoU first, then prefer better overlap.
    cost = np.where(overlaps >= 0.5, 1 - overlaps, 1e6)
    return {
        keys[i]: tracked[j].id
        for i, j in zip(*linear_sum_assignment(cost))
        if overlaps[i, j] >= 0.5
    }


def assess(reference, predictions, pairs, *, trace=None, fps=30):
    """Require a common temporary track on at least half the sampled visit."""
    cost = np.full((len(reference), len(predictions)), 1e6)
    rows = []
    for i, (key, frame) in enumerate(reference):
        ids = [
            linked.get(key)
            for f, linked in pairs.items()
            if frame - 2 * fps <= f <= frame
        ]
        hits = Counter(x for x in ids if x is not None)
        strongest = max(hits.values(), default=0)
        row = dict(
            seconds=frame / fps,
            initial=frame == 2 * fps,
            samples=len(ids),
            supported=hits.total(),
            best_track_samples=strongest,
            matched=False,
        )
        rows.append(row)
        for j, (track, f) in enumerate(predictions):
            if (
                abs(f - frame) <= fps / 2
                and hits[track]
                and 2 * hits[track] >= len(ids)
            ):
                cost[i, j] = abs(f - frame)
    used = set()
    for i, j in zip(*linear_sum_assignment(cost)):
        if cost[i, j] <= fps / 2:
            rows[i].update(matched=True, observed=predictions[j][1] / fps)
            used.add(int(j))
    if trace is not None:
        trace["extras"] = [p for j, p in enumerate(predictions) if j not in used]
    return dict(
        metrics=scores(len(used), len(predictions), len(reference)),
        visits=rows,
        extra_seconds=[
            f / fps for j, (_, f) in enumerate(predictions) if j not in used
        ],
    )


def replay(
    labels,
    records,
    step=STEP,
    *,
    tracker=None,
    engine=None,
    trace=None,
    fusion=None,
    primary=None,
):
    if len(records) != len(range(0, len(labels), step)):
        raise ValueError("Samples do not cover the labelled window")
    tracker = tracker if tracker is not None else ByteTracker(0.45)
    engine = engine if engine is not None else Spatial(ZONES)
    predictions = []
    pairs = {}
    last = {}
    switches = 0
    linked_count = 0
    for i, boxes in enumerate(records):
        frame = i * step
        t = frame / 30
        if fusion is not None:
            raw = primary[i]
            linked = fusion.track(
                tracker, raw, boxes, 960, 540, t, sampled=frame % 6 == 0
            )
        else:
            linked = tracker.update(
                [b if isinstance(b, Box) else Box(tuple(b[0]), b[1]) for b in boxes],
                960,
                540,
                timestamp=t,
            )
        pairs[frame] = pair_boxes(labels[frame], linked)
        linked_count += len(linked)
        for key, track in pairs[frame].items():
            switches += int(key in last and last[key] != track)
            last[key] = track
        engine.expire(t)
        for b in linked:
            for event in engine.update(
                b.id, t, b.foot(960, 540), score=b.score, prior=tracker.starts.get(b.id)
            ):
                if event.kind == "presence":
                    predictions.append((b.id, frame))
    reference = visits(labels)
    if trace is not None:
        trace.update(pairs=pairs, predictions=predictions)
    result = assess(reference, predictions, pairs, trace=trace)
    result["tracking"] = dict(
        switches=switches,
        **scores(
            sum(map(len, pairs.values())),
            linked_count,
            sum(len(labels[f]) for f in pairs),
        ),
    )
    # Same references, same predictions, varying only the match criterion.
    expected = sorted(f for _, f in reference)
    actual = sorted(f for _, f in predictions)
    i = j = matched = 0
    while i < len(expected) and j < len(actual):
        if expected[i] < actual[j] - 15:
            i += 1
        elif actual[j] < expected[i] - 15:
            j += 1
        else:
            i += 1
            j += 1
            matched += 1
    result["time_only"] = scores(matched, len(actual), len(expected))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full", action="store_true", help="Process all frames sequentially"
    )
    full = parser.parse_args().full
    step = 1 if full else STEP
    archive = DATA / "MOT17Labels.zip"
    if digest(archive) != HASHES[archive.name]:
        raise ValueError("Changed annotations")
    scenes = {}
    paired = {}
    with ZipFile(archive) as z:
        for scene, records in collect(full).items():
            labels = [{} for _ in range(LENGTH[scene])]
            lines = z.read(f"train/MOT17-{scene}-FRCNN/gt/gt.txt").decode().splitlines()
            for _, i, _, xy, track, _ in labelled(scene, lines, LENGTH[scene]):
                labels[i][track] = xy
            scenes[scene] = replay(labels, records, step)
            prefix = OUT / f"yolox-{scene}.json"
            if prefix.exists():
                original = json.loads(prefix.read_text())
                if (
                    original["model"] != MODEL_SHA
                    or original["video"] != HASHES[scene + ".mp4"]
                    or original["boxes"][::step] != records[: N // step]
                ):
                    raise ValueError("Different source for frame-rate comparison")
                paired[scene] = {}
                for stride in [1, STEP]:
                    run = replay(labels[:N], original["boxes"][::stride], stride)
                    paired[scene][str(30 // stride)] = dict(
                        supported=run["metrics"], time_only=run["time_only"]
                    )
    rows = [v for s in scenes.values() for v in s["visits"]]
    tp = sum(v["matched"] for v in rows)
    summary = dict(
        metrics=scores(
            tp, tp + sum(len(s["extra_seconds"]) for s in scenes.values()), len(rows)
        ),
        independent_event_labels=False,
        sample_hz=30 / step,
    )
    for initial, name in [(True, "initial"), (False, "later")]:
        group = [r for r in rows if r["initial"] == initial]
        summary[name] = dict(
            reference=len(group),
            matched=sum(r["matched"] for r in group),
            missed_without_overlap=sum(not r["supported"] for r in group),
        )
    print(summary)
    (OUT / ("full-visits.json" if full else "long-visits.json")).write_text(
        json.dumps(dict(summary=summary, scenes=scenes, paired_prefix=paired), indent=2)
    )


if __name__ == "__main__":
    main()
