"""Fixed 5 Hz MOT15 preview box recall. No event labels or threshold tuning."""

import argparse
import csv
import json
from zipfile import ZipFile

import cv2
import numpy as np

from scripts.holdout_cache13 import MODEL_SHA, ROOT, YoloX, defaults, digest, frames
from scripts.mot_long13 import pair_boxes

DATA = ROOT / "datasets/mot15"
OUT = ROOT / "reports/v13/mot15"
LABEL_SHA = "b48ee31a720a3dae558df4303b82924bd862067138bc5376e1c86aadb82f782a"
SCENES = {
    "KITTI-17": (
        1224,
        370,
        10,
        145,
        "887bd89cc52e18472e8fa0cbac5ea1e7893cbfa7e785a7f54999fc74d3973935",
    ),
    "TUD-Stadtmitte": (
        640,
        480,
        25,
        179,
        "057efff329eb73f3434649f9b21b37d0d3ca7de8f194524140161e2d13a6ae33",
    ),
}


def scale(row, sx, sy):
    f, k, x, y, w, h, valid = map(float, row[:7])
    if valid != 1:
        return None
    return (
        int(f) - 1,
        int(k),
        ((x - 1) * sx, (y - 1) * sy, (x - 1 + w) * sx, (y - 1 + h) * sy),
    )


def band(height):
    return "under40" if height < 40 else "40to99" if height < 100 else "100plus"


def evaluate(scene, model, records=None):
    ow, oh, fps, n, sha = SCENES[scene]
    path = DATA / (scene + ".mp4")
    archive = DATA / "MOT15Labels.zip"
    if digest(path) != sha or digest(archive) != LABEL_SHA:
        raise ValueError("Input hash mismatch")
    labels = [{} for _ in range(n)]
    stats = {k: [0, 0] for k in ("under40", "40to99", "100plus")}
    tiles = []
    sampled = 0
    count = 0
    for i, (t, image) in enumerate(frames(path)):
        if i >= n or abs(t - i / fps) > 0.002:
            raise ValueError((scene, i, t))
        count += 1
        if i == 0:
            h, w = image.shape[:2]
            with ZipFile(archive) as z:
                lines = (
                    z.read(f"MOT15Labels/train/{scene}/gt/gt.txt").decode().splitlines()
                )
            for line in csv.reader(lines):
                item = scale(line, w / ow, h / oh)
                if item:
                    f, k, xy = item
                    if not 0 <= f < n or k in labels[f]:
                        raise ValueError("Invalid label")
                    labels[f][k] = xy
        if i in (0, n // 2, n - 1):
            tile = image.copy()
            for x, y, r, b in labels[i].values():
                cv2.rectangle(
                    tile, (round(x), round(y)), (round(r), round(b)), (0, 255, 255), 1
                )
            tiles.append(tile)
        if i % (fps // 5):
            continue
        sampled += 1
        hits = {}
        if model is not None:
            raw = model.analyze(image, tracking=True)[0]
            boxes = [b for b in raw if b.score >= 0.45]
            hits = pair_boxes(labels[i], boxes)
            if records is not None:
                records.append(
                    [
                        t,
                        w,
                        h,
                        labels[i],
                        [[list(map(float, b.xyxy)), float(b.score)] for b in raw],
                    ]
                )
        for k, (_, y, _, b) in labels[i].items():
            totals = stats[band(b - y)]
            totals[0] += int(k in hits)
            totals[1] += 1
    if count != n:
        raise ValueError("Truncated video")
    if not cv2.imwrite(str(OUT / (scene + ".jpg")), np.vstack(tiles)):
        raise OSError(scene)
    return {
        "sampled": sampled,
        "matched_total": stats if model else None,
        "references": [v[1] for v in stats.values()],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    OUT.mkdir(parents=True, exist_ok=True)
    model = None
    if args.score:
        cfg = defaults().model_copy(
            update={
                "model": "weights/yolox.onnx",
                "resolution": 640,
                "confidence": 0.45,
                "inference_threads": 1,
            }
        )
        if digest(ROOT / cfg.model) != MODEL_SHA:
            raise ValueError("Unexpected checkpoint")
        model = YoloX(cfg)
    records = {scene: [] for scene in SCENES}
    report = {scene: evaluate(scene, model, records[scene]) for scene in SCENES}
    print(report)
    if args.score:
        (OUT / "samples.json").write_text(
            json.dumps({"model": MODEL_SHA, "records": records})
        )
        (OUT / "recall.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
