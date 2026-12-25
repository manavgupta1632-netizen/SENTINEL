"""Paired 5 Hz development replay of MOT15's overlap candidate on five other scenes."""

import json

from scripts.holdout13 import (
    FOLLOWUP,
    OUT,
    RATES,
    ByteTracker,
    load_scene,
    score,
    scores,
)


def summarize(rows):
    rows = list(rows)
    totals = {}
    for field in ("events", "tracked"):
        tp, fp, fn = (sum(row[field][k] for row in rows) for k in ("tp", "fp", "fn"))
        totals[field] = scores(tp, tp + fp, tp + fn)
    for k in ("switches", "continuous", "small_hits", "small_total"):
        totals[k] = sum(row[k] for row in rows)
    return totals


def continuity(labels, pairs):
    last = {}
    switches = hits = total = 0
    for frame, linked in sorted(pairs.items()):
        refs = labels[frame]
        last = {k: v for k, v in last.items() if k in refs}
        for k, (_, y, _, b) in refs.items():
            if b - y < 40:
                total += 1
                hits += int(k in linked)
        for k, v in linked.items():
            switches += int(k in last and last[k] != v)
            last[k] = v
    return {"continuous": switches, "small_hits": hits, "small_total": total}


def reason(visit):
    if visit["matched"]:
        return "matched"
    if 2 * visit["supported"] < visit["samples"]:
        return "sparse"
    if 2 * visit["best_track_samples"] < visit["samples"]:
        return "split"
    return "other"


def compare(data, labels, refs, mode):
    results = {}
    for name, threshold in (("baseline", 0.15), ("candidate", 0.10)):
        trace = {}
        tracker = ByteTracker(0.45, buffer=21, overlap=threshold, timing=True)
        report = score(data, labels, refs, mode, tracker=tracker, trace=trace)
        results[name] = {
            k: report[k] for k in ("events", "tracked", "switches", "detector")
        }
        results[name].update(continuity(labels, trace["pairs"]))
        results[name]["support"] = [reason(v) for v in report["visits"]]
        results[name]["matched"] = [v["matched"] for v in report["visits"]]
    a, b = results.values()
    if a["detector"] != b["detector"] or a["small_total"] != b["small_total"]:
        raise ValueError("Unpaired inputs")
    return results


def main():
    report = {}
    for scene in RATES | FOLLOWUP:
        args = load_scene(scene)
        for mode in ("off", "crop"):
            runs = compare(*args, mode)
            report.setdefault(mode, {})[scene] = runs
            print(
                mode,
                scene,
                [
                    (v["events"]["tp"], v["events"]["fp"], v["continuous"])
                    for v in runs.values()
                ],
                flush=True,
            )
    for mode, scenes in report.items():
        for name in ("baseline", "candidate"):
            print(mode, name, summarize(runs[name] for runs in scenes.values()))
        flips = [
            (a, b)
            for runs in scenes.values()
            for a, b in zip(
                runs["baseline"]["matched"], runs["candidate"]["matched"], strict=True
            )
            if a != b
        ]
        print("gained", sum(b for a, b in flips), "lost", sum(a for a, b in flips))
    (OUT / "overlap_transfer.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
