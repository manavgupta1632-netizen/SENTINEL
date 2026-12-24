"""Frozen 15 s, 5 Hz holdout. Never load annotated preview videos for inference."""

import argparse
import json
from itertools import islice
import cv2
from scripts.holdout_labels13 import HASHES
from scripts.focus_cache13 import (
    REGION,
    bounds,
    YoloX,
    digest,
    ROOT,
    defaults,
    MODEL_SHA,
    frames,
)

DATA = ROOT / "datasets/holdout13"
OUT = ROOT / "reports/v13/holdout"
RATES = {"MOT17-09": 30, "MOT20-01": 25, "MOT20-03": 25}
FOLLOWUP = {"MOT20-02": 25, "MOT20-05": 25}


def collect(scene):
    cv2.setNumThreads(1)
    fps = (RATES | FOLLOWUP)[scene]
    path = DATA / (scene + ".mp4")
    if digest(path) != HASHES[path.name]:
        raise ValueError("Unexpected recording")
    OUT.mkdir(exist_ok=True, parents=True)
    cache = OUT / (scene + ".json")
    if cache.exists():
        return
    cfg = defaults().model_copy(
        update=dict(
            model="weights/yolox.onnx",
            resolution=640,
            confidence=0.45,
            inference_threads=1,
        )
    )
    if digest(ROOT / cfg.model) != MODEL_SHA:
        raise ValueError("Wrong checkpoint")
    model = YoloX(cfg)
    records = []
    for f, (t, image) in enumerate(islice(frames(path), fps * 15)):
        if abs(t - f / fps) > 0.001:
            raise ValueError((scene, "timing mismatch", f, t))
        if f % (fps // 5):
            continue
        h, w = image.shape[:2]
        x, y, r, b = bounds(REGION, w, h)
        pair = []
        for source in (image, image[y:b, x:r]):
            pair.append(
                [[a.xyxy, a.score] for a in model.analyze(source, tracking=True)[0]]
            )
        records.append(pair)
        if len(records) % 25 == 0:
            print(scene, len(records), flush=True)
    if len(records) != 75:
        raise ValueError("Short source")
    tmp = cache.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(
            dict(
                video=digest(path),
                model=MODEL_SHA,
                region=REGION,
                width=w,
                height=h,
                fps=fps,
                records=records,
            )
        )
    )
    tmp.replace(cache)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("scenes", nargs="+", choices=RATES | FOLLOWUP)
    for s in p.parse_args().scenes:
        collect(s)
