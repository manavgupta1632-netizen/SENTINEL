"""Review full-frame CAVIAR visit samples without changing benchmark labels."""

import json
from itertools import islice
from statistics import median

import cv2
import numpy as np

from scripts.cctv import frames
from scripts.visit_support13 import DEST, annotations, digest, inputs


def inspect(v, row):
    if digest(row["file"]) != row["hash"]:
        raise ValueError(v["scene"])
    dwell = next(z["dwell"] for z in row["zones"] if z["name"] == v["zone"])
    end = round(v["time"] * 25)
    refs = {
        i: xy
        for _, i, _, xy, k, _ in annotations(v["scene"], row["frames"])
        if k == v["label"] and end - round(dwell * 25) <= i <= end
    }
    if (
        len(refs) != v["frames"]
        or median(b - y for x, y, r, b in refs.values()) != v["height"]
    ):
        raise ValueError("Annotation mismatch")
    idx = sorted(refs)
    sample = [idx[0], idx[len(idx) // 2], idx[-1]]
    images = []
    for i, (_, image) in enumerate(islice(frames(row["file"]), end + 1)):
        if i in sample:
            x, y, r, b = map(round, refs[i])
            cv2.rectangle(image, (x - 3, y - 3), (r + 3, b + 3), (0, 255, 255), 1)
            images.append(image)
    if len(images) != 3:
        raise ValueError("Incomplete samples")
    return np.hstack(images), median(r - x for x, y, r, b in refs.values())


def main():
    rows = inputs()
    visits = json.loads((DEST / "visit_support.json").read_text())
    groups = summarize(visits)
    panels = []
    for i, v in enumerate(visits):
        panel, width = inspect(v, rows[v["scene"]])
        print(i, v["scene"], v["label"], width, v["height"])
        panels.append(panel)
    for i in range(0, len(panels), 4):
        if not cv2.imwrite(
            str(DEST / f"visit_sheet_{i}.png"), np.vstack(panels[i : i + 4])
        ):
            raise OSError("Cannot save sheet")
    (DEST / "visit_review.json").write_text(json.dumps(groups, indent=2))
    print(groups)


# Retrospective review of first, middle and last annotated frames only.
REVIEW = {
    ("Walk2", "1"): ("overhead", "overlapping figures"),
    ("Walk2", "2"): ("overhead", "overlapping figures"),
    ("Meet_WalkSplit", "1"): ("overhead", "bright foreground"),
    ("TwoEnterShop1front", "9"): ("shop front", "unresolved"),
    ("TwoEnterShop1front", "8"): ("shop front", "partial shop display"),
    ("TwoEnterShop1cor", "0"): ("corridor", "distinct figure"),
    ("TwoEnterShop1cor", "1"): ("corridor", "distinct figure"),
    ("TwoEnterShop1cor", "2"): ("corridor", "distinct figure"),
    ("Meet_Crowd", "0"): ("overhead", "low contrast"),
    ("Meet_Crowd", "1"): ("overhead", "low contrast"),
    ("Browse1-additional", "2"): ("overhead", "bright foreground"),
    ("Walk1-additional", "4"): ("overhead", "bright foreground"),
    ("Walk1-additional", "5"): ("overhead", "bright foreground"),
}


def summarize(visits):
    groups = {}
    seen = set()
    for v in visits:
        key = (v["scene"], v["label"])
        if key not in REVIEW or key in seen:
            raise ValueError("Unexpected visit")
        seen.add(key)
        camera, visibility = REVIEW[key]
        size = "under 40 px" if v["height"] < 40 else "40 px or more"
        for group in (camera, visibility, size):
            stats = groups.setdefault(
                group,
                {"visits": 0, "credited": 0, "supported": 0, "frames": 0, "tracked": 0},
            )
            stats["visits"] += 1
            stats["credited"] += v["status"] == "matched"
            stats["supported"] += (
                max(v["tracks"].values(), default=0) * 5 >= 4 * v["frames"]
            )
            stats["frames"] += v["frames"]
            stats["tracked"] += v["tracked"]
    if seen != set(REVIEW):
        raise ValueError("Incomplete review")
    return groups


if __name__ == "__main__":
    main()
