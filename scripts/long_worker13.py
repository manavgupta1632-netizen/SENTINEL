"""Full 429-frame worker check, isolated from the user's database."""

import json
import logging

import cv2

from scripts.holdout13 import HASHES, MODEL_SHA, OUT, ZONES, defaults, paths
from scripts.release import evaluate_clip


def intervals(samples):
    start = 0
    elapsed = 0
    result = []
    for end in samples:
        if end["frames"] - start >= 100 or end is samples[-1]:
            result.append(
                dict(
                    start=start,
                    end=end["frames"],
                    fps=(end["frames"] - start) / (end["seconds"] - elapsed),
                    peak_mib=end["peak_mib"],
                )
            )
            start = end["frames"]
            elapsed = end["seconds"]
    return result


if __name__ == "__main__":
    cv2.setNumThreads(1)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    name = "MOT20-01"
    video = paths(name)[2]
    row = dict(
        hash=HASHES[video.name], frames=429, zones=[z.model_dump() for z in ZONES]
    )
    cfg = defaults().model_copy(
        update=dict(
            inference_threads=1,
            zone_resize_guard=True,
            model="weights/yolox.onnx",
            confidence=0.45,
            resolution=640,
            focus_mode="off",
            movement=True,
        )
    )
    samples = []
    r = evaluate_clip(name, row, video, cfg, samples=samples)
    if r["model"] != MODEL_SHA or samples[-1]["frames"] != 429:
        raise ValueError("Unexpected checkpoint or incomplete run")
    r.update(
        samples=samples,
        intervals=intervals(samples),
        config=cfg.model_dump(),
        hash=row["hash"],
    )
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "long_worker.json").write_text(json.dumps(r, indent=2))
    print(
        {k: v for k, v in r.items() if k not in ("observed", "samples", "config")},
        len(r["observed"]),
    )
