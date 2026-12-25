"""Paired diagnostic replay at fixed detection and scoring thresholds."""

import json
from collections import Counter

from scripts.mot15_tracks import MODEL_SHA, OUT, SCENES, replay
from scripts.mot_long13 import ZONES, Spatial, assess, scores, visits

CONFIGS = {
    "baseline": (21, 0.15),
    "longer": (30, 0.15),
    "lower_overlap": (21, 0.10),
    "both": (30, 0.10),
}


def changes(trace):
    last = {}
    prior = {}
    events = []
    for i, (refs, _, _, matches, active) in enumerate(trace):
        last = {k: v for k, v in last.items() if k in refs}
        for k, tid in matches.items():
            if k in last and last[k][1] != tid:
                j, old = last[k]
                gap = trace[j + 1 : i]
                events.append(
                    {
                        "label": k,
                        "sample": i,
                        "old": old,
                        "new": tid,
                        "gap": len(gap),
                        "strong": sum(k in row[1] for row in gap),
                        "proposal": sum(k in row[2] for row in gap),
                        "old_visible": old in active,
                        "new_previously_other": tid in prior and prior[tid] != k,
                    }
                )
            last[k] = (i, tid)
        prior.update({v: k for k, v in matches.items()})
    return events


def crossings(labels, width):
    result = []
    previous = {}
    for i, refs in enumerate(labels):
        current = {}
        for k, (x, _, r, _) in refs.items():
            delta = x + r - width
            if delta == 0:
                if k in previous:
                    current[k] = previous[k]
                continue
            current[k] = delta > 0
            if k in previous and previous[k] != current[k]:
                result.append((k, i, current[k]))
        previous = current
    return result


def crossing_score(reference, predicted):
    remaining = sorted(reference, key=lambda v: v[1])
    for label, i, right in sorted(predicted, key=lambda v: v[1]):
        for j, (k, f, side) in enumerate(remaining):
            if k == label and side == right and abs(i - f) <= 2:
                remaining.pop(j)
                break
    return scores(len(reference) - len(remaining), len(predicted), len(reference))


def run(records, base, buffer, overlap):
    engine = Spatial(ZONES, min_coverage=0.8, edge_support=True)
    presence = []
    lines = []

    def observe(i, t, w, h, linked, matches, starts):
        labels = {v: k for k, v in matches.items()}
        engine.expire(t)
        for b in linked:
            foot = b.foot(w, h)
            for e in engine.update(
                b.id, t, foot, score=b.score, prior=starts.get(b.id)
            ):
                if e.kind == "presence":
                    presence.append((b.id, i))
                elif e.kind == "crossing":
                    lines.append((labels.get(b.id), i, foot[0] > 0.5))

    trace = []
    rows = replay(
        records, base, buffer=buffer, overlap=overlap, trace=trace, observe=observe
    )
    events = changes(trace)
    if len(events) != sum(r["switches"] for r in rows.values()):
        raise ValueError("Switch accounting differs")
    metrics = {
        "matched": sum(len(m) for _, _, _, m, _ in trace),
        "unmatched": sum(len(a) - len(m) for _, _, _, m, a in trace),
        "changes": len(events),
        "after_gap": sum(e["gap"] > 0 for e in events),
        "previously_other": sum(e["new_previously_other"] for e in events),
        "small": sum(r["small_tracked"] for r in rows.values()),
    }
    labels = [row[3] for row in records]
    width = records[0][1]
    dwell = assess(
        visits(labels, 5, width),
        presence,
        {i: r[3] for i, r in enumerate(trace)},
        fps=5,
    )["metrics"]
    line = crossing_score(crossings(labels, width), lines)
    print("presence", dwell, "line", line)
    return {"metrics": metrics, "events": events, "presence": dwell, "crossing": line}


def main():
    cache = json.loads((OUT / "samples.json").read_text())
    if cache["model"] != MODEL_SHA:
        raise ValueError("Checkpoint mismatch")
    base = json.loads((OUT / "recall.json").read_text())
    prior = json.loads((OUT / "continuity.json").read_text())
    result = {}
    for name, config in CONFIGS.items():
        result[name] = {}
        for scene in SCENES:
            data = run(cache["records"][scene], base[scene], *config)
            result[name][scene] = data
            m = data["metrics"]
            print(name, scene, m)
            if name == "baseline":
                old = prior[scene]["total"]
                if (m["matched"], m["changes"], m["after_gap"]) != (
                    old["tracked"],
                    old["switches"],
                    old["after_gap"],
                ):
                    raise ValueError("Baseline drift")
                print(Counter(e["gap"] for e in data["events"]))
                print(
                    Counter(
                        (
                            "adjacent"
                            if not e["gap"]
                            else "strong"
                            if e["strong"]
                            else "proposal"
                            if e["proposal"]
                            else "none",
                            e["new_previously_other"],
                            e["old_visible"],
                        )
                        for e in data["events"]
                    )
                )
    (OUT / "switches.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
