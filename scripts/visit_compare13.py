"""Compare box and track support on the same frozen YOLOX-S misses."""

import json

from scripts.compare13 import ROOT, cache
from scripts.visit_support13 import DEST, OUT, digest, inputs, replay


def check_cache(data, sha, legacy=False):
    if not legacy and data["model"] != sha:
        raise ValueError("Checkpoint mismatch")
    if any(abs(t - i / 25) > 0.001 for i, (t, _) in enumerate(data["frames"])):
        raise ValueError("Frame timing mismatch")


def coverage(visits):
    return {
        **{
            k: sum(v[k] for v in visits) for k in ("frames", "raw", "strong", "tracked")
        },
        "visits_with_tracks": sum(bool(v["tracks"]) for v in visits),
        "single_id_80pct": sum(
            max(v["tracks"].values(), default=0) * 5 >= 4 * v["frames"] for v in visits
        ),
    }


def key(v):
    return tuple(v[k] for k in ("scene", "zone", "time", "label", "frames", "height"))


def main():
    guard = json.loads((DEST / "guard.json").read_text())
    frozen = json.loads((DEST / "visit_support.json").read_text())
    missed = [key(v) for v in frozen if v["status"] == "missed"]
    if len(set(missed)) != 9 or len(frozen) != 13:
        raise ValueError("Unexpected baseline")
    rows = inputs()
    results = {}
    for model in ("yolox", "yolox_m", "yolo11s", "yolov8s", "yolov8n"):
        sha = digest(ROOT / "weights" / f"{model}.onnx")
        if sha != guard[model]["sha256"]:
            raise ValueError(model)
        visits = []
        for name, row in rows.items():
            if row["split"] != "development":
                continue
            legacy = model == "yolox"
            path = OUT / f"yolox-{name}.json" if legacy else cache(model, name)
            data = json.loads(path.read_text())
            check_cache(data, sha, legacy)
            visits.extend(replay(name, row, data))
        indexed = {key(v): v for v in visits}
        if (
            len(indexed) != 13
            or len(visits) != 13
            or set(indexed) != set(map(key, frozen))
        ):
            raise ValueError("Reference mismatch")
        selected = [indexed[k] for k in missed]
        if model == "yolox" and coverage(selected) != coverage(
            [v for v in frozen if v["status"] == "missed"]
        ):
            raise ValueError("Baseline changed")
        results[model] = {
            "summary": coverage(selected),
            "visits": selected,
            "sha256": sha,
        }
        print(
            model,
            coverage(selected),
            [
                (v["scene"], v["label"], v["raw"], v["strong"], v["tracks"])
                for v in selected
                if v["raw"]
            ],
        )
    (DEST / "visit_comparison.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
