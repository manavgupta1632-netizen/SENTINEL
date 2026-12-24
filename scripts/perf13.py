"""Sequential local CPU smoke benchmark using the full app and a temporary DB."""

import sys
import json
import logging
import cv2
from scripts.release import evaluate_clip
from scripts.audit13 import DATA, DEST, FROZEN
from backend.app.core.settings import defaults
from scripts.assets13 import MODELS
from backend.app.vision.objects import MODEL_SHA

if __name__ == "__main__":
    cv2.setNumThreads(1)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    name = "Meet_WalkTogether2"
    row = json.loads(FROZEN.read_text())[name]
    DEST.mkdir(parents=True, exist_ok=True)
    for model in sys.argv[1:] or ["yolox", "yolo11s"]:
        cfg = defaults().model_copy(update={"model": f"weights/{model}.onnx"})
        expected = MODEL_SHA if model == "yolox" else MODELS[model][1]
        result = evaluate_clip(name, row, DATA / "extra" / row["path"], cfg)
        if result["model"] != expected:
            raise ValueError("Unexpected model")
        result.update(config=cfg.model_dump(), hash=row["hash"])
        (DEST / f"perf-{model}-threads{cfg.inference_threads}.json").write_text(
            json.dumps(result, indent=2)
        )
        print(model, result, flush=True)
