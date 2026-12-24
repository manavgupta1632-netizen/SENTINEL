"""Score cached local predictions. Neither split is an independent final test."""

import json
import sys
from scripts.screen13 import inputs, cache, digest
from scripts.audit13 import (
    DEST,
    ROOT,
    OUT,
    annotations,
    flatten,
    Spatial,
    Zone,
    ByteTracker,
    Box,
)
from backend.app.services.evaluation import audit_events, box_metrics, event_metrics


def passes(metrics):
    return all(
        metrics.get(k) is not None and 0.7 <= metrics[k] <= 1
        for k in ("precision", "recall", "f1")
    )


def report(ref, pred):
    result = audit_events(ref, pred)
    result["meets_threshold"] = passes(result["metrics"])
    result["features"] = {}
    for name, kinds in {
        "movement": {"stationary", "repeat visit", "repeated turns"},
        "line": {"crossing"},
        "presence": {"presence"},
        "fence": {"fence entry", "fence exit"},
        "zone": {"entry", "exit"},
    }.items():
        result["features"][name] = event_metrics(
            [e for e in ref if e["kind"] in kinds],
            [e for e in pred if e["kind"] in kinds],
            None,
        )
    return result


def score(
    rows,
    model,
    confidence=0.45,
    buffer=15,
    *,
    overlap=0.1,
    coverage=0.0,
    edge_support=False,
    timing=False,
    resize_guard=False,
):
    sha = digest(ROOT / "weights" / (model + ".onnx"))
    result = dict(
        model=model,
        sha256=sha,
        confidence=confidence,
        buffer=buffer,
        independent=False,
        overlap=overlap,
        coverage=coverage,
    )
    for split in ("development", "validation"):
        ref = []
        pred = []
        truth = []
        raw = []
        tracks = []
        for name, row in rows.items():
            if row["split"] != split:
                continue
            legacy = model == "yolox" and split == "development"
            src = OUT / f"yolox-{name}.json" if legacy else cache(model, name)
            data = json.loads(src.read_text())
            expected = (
                "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"
                if legacy
                else data["model"]
            )
            if (
                sha != expected
                or data["hash"] != row["hash"]
                or len(data["frames"]) != row["frames"]
                or digest(row["file"]) != row["hash"]
            ):
                raise ValueError(name)
            if split == "development":
                truth.extend(annotations(name, row["frames"]))
            ref.extend(flatten(name, row["reference"]))
            tracker = ByteTracker(
                confidence, buffer=buffer, overlap=overlap, timing=timing
            )
            engine = Spatial(
                [Zone.model_validate(z) for z in row["zones"]],
                movement=True,
                min_coverage=coverage,
                edge_support=edge_support,
            )
            for i, (t, boxes) in enumerate(data["frames"]):
                det = [Box(tuple(b), s) for b, s in boxes]
                tracked = tracker.update(det, 384, 288, timestamp=t)
                if split == "development":
                    raw.extend(
                        (name, i, "person", b.xyxy, None, b.score)
                        for b in det
                        if b.score >= confidence
                    )
                    tracks.extend(
                        (name, i, "person", b.xyxy, b.id, b.score) for b in tracked
                    )
                engine.expire(t)
                for b in tracked:
                    pred.extend(
                        flatten(
                            name,
                            [
                                (e.zone, e.kind, round(t, 2))
                                for e in engine.update(
                                    b.id,
                                    t,
                                    b.foot(384, 288),
                                    score=b.score,
                                    prior=tracker.starts.get(b.id),
                                    width=(b.xyxy[2] - b.xyxy[0]) / 384
                                    if resize_guard
                                    else None,
                                )
                            ],
                        )
                    )
        result[split] = report(ref, pred)
        if truth:
            result.update(
                raw=box_metrics(truth, raw), tracked=box_metrics(truth, tracks)
            )
    return result


def save(results):
    for r in results:
        print(
            r["model"],
            r["confidence"],
            r["buffer"],
            [
                (s, *(r[s]["metrics"][k] for k in ("tp", "fp", "fn", "f1")))
                for s in ("development", "validation")
            ],
            r["tracked"]["id_switches"],
            flush=True,
        )
        output = DEST / f"score-{r['model']}-{r['confidence']}-{r['buffer']}.json"
        tmp = output.with_suffix(".tmp")
        tmp.write_text(json.dumps(r, indent=2))
        tmp.replace(output)


if __name__ == "__main__":
    rows = inputs()
    for model in sys.argv[1:] or ["yolox", "yolo11s", "yolov8s", "yolox_m"]:
        for confidence in [0.45] if model == "yolox" else [0.45, 0.35, 0.25, 0.15]:
            save([score(rows, model, confidence)])
        if model in ("yolox", "yolo11s"):
            save([score(rows, model, buffer=30)])
