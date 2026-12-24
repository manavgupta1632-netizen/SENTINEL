"""Per-recording density and disputed CAVIAR alert diagnostics. No changes to scores."""

import csv
import json

from backend.app.vision.detection import Box
from backend.app.vision.focus import overlap
from scripts.holdout13 import FOLLOWUP, OUT, RATES, scores
from scripts.zone_trace13 import DEST, annotations


def compare_box(xy, ref):
    x, y, r, b = xy
    left, top, right, bottom = ref
    inside = max(0, min(r, right) - max(x, left)) * max(0, min(b, bottom) - max(y, top))
    return dict(
        iou=overlap(Box(xy, 1), Box(ref, 1)),
        covered=inside / ((right - left) * (bottom - top)),
        base_error_px=abs(b - bottom),
    )


def sensitivity(metrics, disputed):
    """Show the impact of withdrawing credit without dropping a prediction or label."""
    tp = metrics["tp"]
    if not 0 <= disputed <= tp:
        raise ValueError("Disputed count must be within the original matches")
    return [
        scores(tp - i, tp + metrics["fp"], tp + metrics["fn"])
        for i in range(disputed + 1)
    ]


def cases():
    recorded = json.loads((DEST / "residuals.json").read_text())
    result = {}
    for scene, kind in [
        ("Meet_WalkSplit", "presence"),
        ("Walk1-additional", "crossing"),
    ]:
        refs = {i: xy for _, i, _, xy, k, _ in annotations(scene, 125) if k == "1"}
        (case,) = [
            e
            for e in recorded[scene]
            if e["kind"] == kind and e["status"] == "matched" and not e["matched"]
        ]
        if kind == "presence":
            if not all(
                40 < (refs[i][0] + refs[i][2]) / 2 < 160 and 148 < refs[i][3] < 230
                for i in range(51)
            ):
                raise ValueError("Missing continuous XML visit")
        elif not (
            refs[51][3] > 205 > refs[52][3]
            and 97 < (refs[52][0] + refs[52][2]) / 2 < 320
        ):
            raise ValueError("Missing XML crossing")
        details = [
            dict(frame=a["frame"], **compare_box(a["box"], refs[a["frame"]]))
            for a in case["history"]
        ]
        result[scene] = dict(
            reference_label="1", kind=kind, track=case["track"], details=details
        )
        print(
            scene,
            len(details),
            min(a["covered"] for a in details),
            max(a["covered"] for a in details),
            max(a["iou"] for a in details),
            details[-1],
        )
    (DEST / "disputed.json").write_text(json.dumps(result, indent=2))
    metrics = json.loads((DEST / "guard.json").read_text())["yolox"]["development"][
        "metrics"
    ]
    (DEST / "sensitivity.json").write_text(
        json.dumps(sensitivity(metrics, len(result)), indent=2)
    )


def density():
    original = json.loads((OUT / "scores.json").read_text())["scenes"]
    follow = json.loads((OUT / "followup.json").read_text())["scenes"]
    rows = []
    for scene in [*RATES, *FOLLOWUP]:
        a, b = (
            (original[scene]["runs"]["off"], original[scene]["runs"]["crop"])
            if scene in RATES
            else (follow[scene]["standard"], follow[scene]["crop"])
        )
        n = a["detector"]["tp"] + a["detector"]["fn"]
        if n != b["detector"]["tp"] + b["detector"]["fn"] or len(a["visits"]) != len(
            b["visits"]
        ):
            raise ValueError(scene)
        for mode, r in [("standard", a), ("crop", b)]:
            e = r["events"]
            rows.append(
                dict(
                    scene=scene,
                    mean_boxes=n / 75,
                    mode=mode,
                    box_recall=r["detector"]["recall"],
                    switches=r["switches"],
                    visits=len(r["visits"]),
                    **e,
                )
            )
    rows.sort(key=lambda r: r["mean_boxes"])
    with (OUT / "density.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(
            r["scene"],
            round(r["mean_boxes"], 1),
            r["mode"],
            round(r["box_recall"] * 100, 2),
            r["tp"],
            r["visits"],
            r["fp"],
            round(r["f1"] * 100, 2),
        )


if __name__ == "__main__":
    cases()
    density()
