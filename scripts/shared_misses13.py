"""Local CAVIAR inspection of the six visits without any assigned proposals."""

import json
from itertools import islice

import cv2
import numpy as np

from scripts.cctv import frames
from scripts.diagnostics13 import annotations, compare_box
from scripts.visit_compare13 import DEST, OUT, cache, check_cache, inputs, key
from scripts.visit_support13 import digest


def shared(results):
    if set(results) != {"yolox", "yolox_m", "yolo11s", "yolov8s", "yolov8n"}:
        raise ValueError("Incomplete comparison")
    groups = [{key(v) for v in r["visits"] if not v["raw"]} for r in results.values()]
    return sorted(set.intersection(*groups))


def closest(ref, proposals):
    return max((compare_box(xy, ref)["iou"] for xy, _ in proposals), default=0.0)


def panel(image, box):
    x, y, r, b = box
    left = max(0, min(288, int((x + r) / 2) - 48))
    top = max(0, min(216, int((y + b) / 2) - 36))
    crop = cv2.resize(
        image[top : top + 72, left : left + 96],
        (288, 216),
        interpolation=cv2.INTER_NEAREST,
    )
    marked = crop.copy()
    cv2.rectangle(
        marked,
        (round(3 * (x - left)), round(3 * (y - top))),
        (round(3 * (r - left)), round(3 * (b - top))),
        (0, 255, 255),
        1,
    )
    return np.hstack((crop, marked))


def main():
    results = json.loads((DEST / "visit_comparison.json").read_text())
    rows = inputs()
    output = []
    panels = []
    for scene, zone, time, label, count, height in shared(results):
        row = rows[scene]
        if digest(row["file"]) != row["hash"]:
            raise ValueError(scene)
        dwell = next(z["dwell"] for z in row["zones"] if z["name"] == zone)
        start, end = round((time - dwell) * 25), round(time * 25)
        refs = {
            i: xy
            for _, i, _, xy, k, _ in annotations(scene, row["frames"])
            if k == label and start <= i <= end
        }
        if len(refs) != count:
            raise ValueError("Annotation window mismatch")
        by_model = {}
        for model, record in results.items():
            legacy = model == "yolox"
            path = OUT / f"yolox-{scene}.json" if legacy else cache(model, scene)
            data = json.loads(path.read_text())
            check_cache(data, record["sha256"], legacy)
            if data["hash"] != row["hash"] or len(data["frames"]) != row["frames"]:
                raise ValueError(path)
            by_model[model] = [
                closest(ref, data["frames"][i][1]) for i, ref in refs.items()
            ]
        best = [max(values) for values in zip(*by_model.values(), strict=True)]
        indices = sorted(refs)
        sample = [indices[0], indices[count // 2], indices[-1]]
        tiles = [
            panel(image, refs[i])
            for i, (_, image) in enumerate(islice(frames(row["file"]), end + 1))
            if i in sample
        ]
        if len(tiles) != 3:
            raise ValueError("Incomplete video")
        panels.append(np.hstack(tiles))
        entry = {
            "scene": scene,
            "label": label,
            "height": height,
            "frames": count,
            "samples": sample,
            "overlap": sum(v > 0 for v in best),
            "iou30": sum(v >= 0.3 for v in best),
            "iou50": sum(v >= 0.5 for v in best),
            "peak": round(max(best), 4),
            "per_model_peak": {k: round(max(v), 4) for k, v in by_model.items()},
        }
        print(entry)
        output.append(entry)
    if len(output) != 6:
        raise ValueError("Shared miss set changed")
    if not cv2.imwrite(str(DEST / "shared_misses.png"), np.vstack(panels)):
        raise OSError("Cannot write local inspection sheet")
    (DEST / "shared_misses.json").write_text(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
