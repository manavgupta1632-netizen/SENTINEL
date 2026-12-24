"""One sequential 5 Hz crop pass per MOT scene, reused for all variants."""

import json
from time import perf_counter
import cv2
from backend.app.vision.focus import bounds
from scripts.mot_long13 import (
    LENGTH,
    OUT,
    DATA,
    MODEL_SHA,
    HASHES,
    defaults,
    YoloX,
    digest,
    ROOT,
    frames,
)

REGION = (0.25, 0, 0.75, 0.8)


def collect():
    cv2.setNumThreads(1)
    cfg = defaults().model_copy(
        update=dict(model="weights/yolox.onnx", resolution=640, inference_threads=1)
    )
    if digest(ROOT / cfg.model) != MODEL_SHA:
        raise ValueError("Wrong weights")
    detector = YoloX(cfg)
    OUT.mkdir(parents=True, exist_ok=True)
    x, y, r, btm = bounds(REGION, 960, 540)
    for scene, size in LENGTH.items():
        video = DATA / f"{scene}.mp4"
        if digest(video) != HASHES[video.name]:
            raise ValueError("Wrong video")
        target = OUT / f"focus-{scene}.json"
        if target.exists():
            continue
        crops, full_ms, crop_ms = [], [], []
        for i, (t, image) in enumerate(frames(video)):
            if i % 6:
                continue
            if abs(t - i / 30) > 0.001 or image.shape[:2] != (540, 960):
                raise ValueError("Unexpected source")
            if i % 30 == 0:
                start = perf_counter()
                detector.analyze(image, tracking=True)
                full_ms.append(1000 * (perf_counter() - start))
            start = perf_counter()
            boxes = detector.analyze(image[y:btm, x:r], tracking=True)[0]
            crop_ms.append(1000 * (perf_counter() - start))
            crops.append([[b.xyxy, b.score] for b in boxes])
            if len(crops) % 25 == 0:
                print(scene, len(crops), flush=True)
        if len(crops) != size // 6:
            raise ValueError("Incomplete scene")
        tmp = target.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                dict(
                    region=REGION,
                    step=6,
                    video=HASHES[video.name],
                    model=MODEL_SHA,
                    crops=crops,
                    full_ms=full_ms,
                    crop_ms=crop_ms,
                )
            )
        )
        tmp.replace(target)


if __name__ == "__main__":
    collect()
