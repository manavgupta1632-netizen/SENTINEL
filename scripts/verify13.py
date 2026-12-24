"""Local verification sheets and per-alert audit against original annotations."""

import json
import csv
from statistics import median
import cv2
import numpy as np
from scripts.holdout_labels13 import OUT, paths, read, intervals


def panels(scene, requests):
    cap = cv2.VideoCapture(
        str(paths(scene)[2]), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1]
    )
    if not cap.isOpened():
        raise ValueError(scene)
    w, h, fps, n = [int(cap.get(prop)) for prop in (3, 4, 5, 7)]
    labels, vis = read(scene, w, h, n if requests else fps * 15, fps)
    if not requests:
        requests = {f: [] for f in (0, 7 * fps, 14 * fps)}
    result = {}
    for f in range(max(requests) + 1):
        ok, frame = cap.read()
        if not ok:
            raise ValueError(scene)
        if f not in requests:
            continue
        if not requests[f]:
            for k, xy in labels[f].items():
                l, t, r, b = map(int, xy)
                cv2.rectangle(frame, (l, t), (r, b), (0, 255, 100), 1)
            result[f] = cv2.resize(frame, (480, round(480 * h / w)))
        for k in requests[f]:
            if k not in labels[f]:
                result[f, k] = np.zeros((118, 144, 3), np.uint8)
                continue
            l, t, r, b = map(int, labels[f][k])
            side = max(84, b - t + 34, r - l + 34)
            x = max(0, (l + r - side) // 2)
            y = max(0, (b + t - side) // 2)
            view = frame[y : y + side, x : x + side].copy()
            for p in (0.3, 0.7):
                xx = int(w * p) - x
                cv2.line(view, (xx, 0), (xx, side), (0, 190, 255), 1)
            cv2.rectangle(view, (l - x, t - y), (r - x, b - y), (0, 255, 70), 1)
            result[f, k] = cv2.resize(view, (144, 118))
    cap.release()
    return result


def audit():
    data = json.loads((OUT.parent / "mot17/stability-combined.json").read_text())
    rows = []
    for scene, r in data["scenes"].items():
        name = "MOT17-" + scene
        labels, vis = read(name, 960, 540, 600 if scene == "02" else 1050, 30)
        spans = intervals(labels, 960)
        req = {}
        group = []
        seen = set()
        for e in sorted(r["extras"], key=lambda item: item["frame"]):
            if e["reason"] != "outside timing window":
                continue
            k, f = e["reference"], e["frame"]
            valid = [(a, b) for a, b in spans[k] if b - a >= 60]
            if not valid or sorted(f - a - 60 for a, b in valid) != sorted(
                e["offsets"]
            ):
                raise ValueError("Label span disagrees with recorded reference")
            a, b = min(valid, key=lambda ab: abs(f - ab[0] - 60))
            ref = a + 60
            original = next(
                v for v in r["visits"] if v["reference"] == k and v["frame"] == ref
            )
            outcome = (
                "repeat after matched alert"
                if original["matched"]
                else "repeat after late alert"
                if (k, ref) in seen
                else "first late alert"
            )
            seen.add((k, ref))
            group.append((k, a, ref, f))
            for i in [a, ref, f - 60, f]:
                req.setdefault(i, []).append(k)
            support = sum(
                k in labels[i] and 0.3 < sum(labels[i][k][::2]) / 1920 < 0.7
                for i in range(f - 60, f + 1)
            )
            status = (
                "same continuous visit"
                if a <= f - 60 <= f <= b
                else "outside reference span"
            )
            rows.append(
                dict(
                    scene=name,
                    label_id=k,
                    track=e["track"],
                    start=a,
                    reference=ref,
                    alert=f,
                    delay_s=round((f - ref) / 30, 3),
                    last_inside=b,
                    inside_frames=support,
                    matched_frames=e["hits"],
                    visibility=round(median(vis[i, k] for i in range(a, ref + 1)), 3),
                    status=status,
                    outcome=outcome,
                    reference_diagnosis=original["reason"],
                    reference_track_frames=original["best_track_samples"],
                    reference_raw_frames=original["raw"],
                )
            )
        images = panels(name, req)
        sheet = []
        for k, a, ref, f in group:
            row = np.hstack([images[i, k] for i in [a, ref, f - 60, f]])
            cv2.putText(
                row,
                f"{scene} label {k}  frames {a} / {ref} / {f - 60} / {f}",
                (3, 14),
                0,
                0.46,
                (255, 255, 255),
                1,
            )
            sheet.append(row)
        cv2.imwrite(str(OUT / f"audit-{scene}.jpg"), np.vstack(sheet))
    with (OUT / "timing16.csv").open("w", newline="") as file:
        w = csv.DictWriter(file, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    OUT.mkdir(exist_ok=True, parents=True)
    audit()
    for scene in ("MOT17-09", "MOT20-01", "MOT20-03"):
        cv2.imwrite(
            str(OUT / (scene + "-labels.jpg")),
            np.vstack(list(panels(scene, None).values())),
        )
