"""Reconcile crop-mode development visits with visibility and alert timing."""

import json
from collections import Counter
from statistics import median

from scripts.holdout13 import FOLLOWUP, OUT, RATES, load_scene, score, scores
from scripts.holdout_labels13 import read
from scripts.overlap_transfer13 import reason


def diagnose(group, accepted, available, ids, offsets, fps):
    half = len(ids) / 2
    if group == "sparse":
        if accepted >= half:
            return "accepted coverage sufficient"
        if available >= half:
            return "proposal coverage sufficient only"
        return "proposal coverage sparse"
    if group != "other":
        return group
    if not offsets:
        return "no same-track alert"
    if any(abs(x) <= fps / 2 for x in offsets):
        return "competing match"
    return "early" if min(offsets, key=abs) < 0 else "late"


def main():
    frozen = json.loads((OUT / "overlap_transfer.json").read_text())["crop"]
    rows = []
    totals = Counter()
    for scene in RATES | FOLLOWUP:
        data, labels, refs = load_scene(scene)
        fps = data["fps"]
        _, vis = read(scene, data["width"], data["height"], len(labels), fps)
        trace = {}
        run = score(data, labels, refs, "crop", trace=trace)
        prior = frozen[scene]["baseline"]
        if (
            run["events"] != prior["events"]
            or [reason(v) for v in run["visits"]] != prior["support"]
        ):
            raise ValueError("Replay drift")
        totals.update({k: run["events"][k] for k in ("tp", "fp", "fn")})
        for (k, end), visit in zip(refs, run["visits"], strict=True):
            window = [f for f in trace["pairs"] if end - 2 * fps <= f <= end]
            ids = [trace["pairs"][f].get(k) for f in window]
            dominant = {
                tid
                for tid, n in Counter(ids).items()
                if tid is not None and 2 * n >= len(ids)
            }
            offsets = [f - end for tid, f in trace["predictions"] if tid in dominant]
            accepted = sum(k in trace["accepted"][f] for f in window)
            available = sum(k in trace["available"][f] for f in window)
            group = reason(visit)
            rows.append(
                {
                    "scene": scene,
                    "label": k,
                    "frame": end,
                    "group": group,
                    "reason": diagnose(group, accepted, available, ids, offsets, fps),
                    "samples": len(window),
                    "accepted": accepted,
                    "available": available,
                    "visibility": median(vis[f, k] for f in window),
                    "offset_frames": offsets,
                }
            )
    metrics = scores(totals["tp"], totals["tp"] + totals["fp"], len(rows))
    if len(rows) != 311 or totals["fn"] != metrics["fn"]:
        raise ValueError("Incomplete accounting")
    print(metrics)
    for group in ("matched", "sparse", "split", "other"):
        selected = [r for r in rows if r["group"] == group]
        print(
            group,
            len(selected),
            Counter(r["reason"] for r in selected),
            sum(r["visibility"] < 0.5 for r in selected),
            median(r["visibility"] for r in selected),
        )
    (OUT / "closure.json").write_text(
        json.dumps({"metrics": metrics, "visits": rows}, indent=2)
    )


if __name__ == "__main__":
    main()
