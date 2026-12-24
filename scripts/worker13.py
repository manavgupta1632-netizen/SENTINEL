"""One-thread full worker replay in isolated databases on two affected clips."""

import json
import logging
import cv2
from scripts.release import evaluate_clip
from scripts.audit13 import DATA, FROZEN
from scripts.windows13 import OUT, defaults, MODEL_SHA

if __name__ == "__main__":
    cv2.setNumThreads(1)
    logging.getLogger("httpx").setLevel(logging.WARNING)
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
    rows = json.loads(FROZEN.read_text())
    OUT.mkdir(exist_ok=True)
    results = {}
    for name in ("Meet_WalkSplit", "Meet_Crowd"):
        row = rows[name]
        result = evaluate_clip(name, row, DATA / "extra" / row["path"], cfg)
        if result["model"] != MODEL_SHA:
            raise ValueError("Wrong checkpoint")
        result.update(hash=row["hash"], config=cfg.model_dump())
        results[name] = result
        print(name, result, flush=True)
    (OUT / "worker13.json").write_text(json.dumps(results, indent=2))
