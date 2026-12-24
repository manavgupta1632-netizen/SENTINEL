"""Replay only existing development detections. No detector or media decoding."""

import argparse
import json
from zipfile import ZipFile
from scripts.mot_long13 import (
    LENGTH,
    DATA,
    HASHES,
    MODEL_SHA,
    OUT,
    digest,
    labelled,
    replay,
)
from backend.app.vision.tracking import ByteTracker
from backend.app.rules.engine import Spatial
from scripts.mot13 import ZONES
from backend.app.core.settings import defaults
from backend.app.services.evaluation import scores


def publish(runs=None):
    """Combine the two scene replays only when both use the same settings."""
    cfg = defaults()
    if runs is None:
        runs = [json.loads((OUT / f"continuity-{s}.json").read_text()) for s in LENGTH]
    for step, name in [(1, "full"), (6, "long")]:

        def select(items, overlap, coverage):
            (result,) = [
                r
                for r in items
                if (r["step"], r["overlap"], r["coverage"]) == (step, overlap, coverage)
            ]
            return result

        if isinstance(runs, dict):
            prior, current = runs[step]
        else:
            prior = [select(items, 0.1, 0) for items in runs]
            current = [
                select(items, cfg.track_overlap, cfg.dwell_coverage) for items in runs
            ]
        rows = [r for c in current for r in c["visits"]]
        tp = sum(r["matched"] for r in rows)
        fp = sum(len(c["extra_seconds"]) for c in current)
        summary = dict(
            metrics=scores(tp, tp + fp, len(rows)),
            independent_event_labels=False,
            sample_hz=30 / step,
            overlap=cfg.track_overlap,
            coverage=cfg.dwell_coverage,
            frame_edge=current[0].get("frame_edge", False),
            buffer=current[0].get("buffer", 15),
            previous_switches=sum(c["tracking"]["switches"] for c in prior),
            switches=sum(c["tracking"]["switches"] for c in current),
            previous_extras=sum(c["metrics"]["fp"] for c in prior),
        )
        for initial, group in [(True, "initial"), (False, "later")]:
            visits = [r for r in rows if r["initial"] == initial]
            summary[group] = dict(
                reference=len(visits), matched=sum(v["matched"] for v in visits)
            )
        path = OUT / f"updated-{name}-visits.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                dict(summary=summary, scenes=dict(zip(LENGTH, current))), indent=2
            )
        )
        tmp.replace(path)
        print(summary)


def read_scene(scene):
    archive = DATA / "MOT17Labels.zip"
    if digest(archive) != HASHES[archive.name]:
        raise ValueError("Wrong label archive")
    size = LENGTH[scene]
    labels = [{} for _ in range(size)]
    with ZipFile(archive) as z:
        lines = z.read(f"train/MOT17-{scene}-FRCNN/gt/gt.txt").decode().splitlines()
        for _, i, _, xy, track, _ in labelled(scene, lines, size):
            labels[i][track] = xy
    boxes = []
    for start in range(0, size, 150):
        data = json.loads((OUT / f"full-yolox-{scene}-{start}.json").read_text())
        if (
            data["model"] != MODEL_SHA
            or data["video"] != HASHES[scene + ".mp4"]
            or data["start"] != start
            or len(data["boxes"]) != min(size - start, 150)
        ):
            raise ValueError("Unexpected cache")
        boxes.extend(data["boxes"])
    return labels, boxes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", choices=[*LENGTH, "publish", "caviar"])
    args = parser.parse_args()
    if args.scene == "publish":
        publish()
        return
    if args.scene == "caviar":
        from scripts.compare13 import inputs, score

        rows = inputs()
        cfg = defaults()
        comparisons = [
            score(rows, "yolox"),
            score(
                rows,
                "yolox",
                overlap=cfg.track_overlap,
                coverage=cfg.dwell_coverage,
                buffer=cfg.track_buffer,
            ),
        ]
        (OUT.parent / "continuity-caviar.json").write_text(
            json.dumps(comparisons, indent=2)
        )
        for r in comparisons:
            print(
                r["development"]["metrics"],
                r["validation"]["metrics"],
                r["tracked"]["id_switches"],
            )
        return
    labels, boxes = read_scene(args.scene)
    results = []
    cfg = defaults()
    for step in [1, 6]:
        for overlap, coverage in [
            (0.1, 0),
            (cfg.track_overlap, 0),
            (0.1, cfg.dwell_coverage),
            (cfg.track_overlap, cfg.dwell_coverage),
        ]:
            tracker = ByteTracker(0.45, overlap=overlap)
            result = replay(
                labels,
                boxes[::step],
                step,
                tracker=tracker,
                engine=Spatial(ZONES, min_coverage=coverage, frame_edge=False),
            )
            results.append(
                dict(step=step, overlap=overlap, coverage=coverage, **result)
            )
            m = result["metrics"]
            print(
                step,
                overlap,
                coverage,
                m["tp"],
                m["fp"],
                result["tracking"]["switches"],
                flush=True,
            )
    (OUT / f"continuity-{args.scene}.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
