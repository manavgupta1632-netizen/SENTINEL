"""Audit cached CAVIAR matches without changing the historical event scorer."""

import json
from collections import Counter
from pathlib import Path


def key(scene, zone, kind, time, status):
    return scene, zone, kind, round(time, 2), status


def metrics(tp, predictions, references):
    def rate(n, d):
        return round(n / d, 5) if d else None

    return {
        "tp": tp,
        "fp": predictions - tp,
        "fn": references - tp,
        "precision": rate(tp, predictions),
        "recall": rate(tp, references),
        "f1": rate(2 * tp, predictions + references),
    }


def audit(records, replay):
    expected = Counter(
        key(r["scene"], r["zone"], r["kind"], r["actual"], r["status"])
        for r in records
        if r["actual"] is not None
    )
    flags = []
    for scene, events in replay.items():
        for e in events:
            k = key(scene, e["zone"], e["kind"], e["time"], e["status"])
            expected[k] -= 1
            n = e["observations"]
            if not 0 < n <= len(e["history"]):
                raise ValueError("Invalid window")
            links = [a["label"] for a in e["history"][-n:] if a["label"] is not None]
            if len(links) != e["matched"]:
                raise ValueError("Inconsistent association count")
            if e["status"] == "matched" and not links:
                flags.append(
                    {
                        "scene": scene,
                        "zone": e["zone"],
                        "kind": e["kind"],
                        "time": e["time"],
                        "track": e["track"],
                        "observations": n,
                    }
                )
    if any(expected.values()):
        raise ValueError("Replay and scorecard differ")
    scores = {}
    for kind in ["all", *sorted({r["kind"] for r in records})]:
        counts = Counter(
            r["status"] for r in records if kind == "all" or r["kind"] == kind
        )
        withheld = sum(kind == "all" or f["kind"] == kind for f in flags)
        tp = counts["matched"]
        totals = tp + counts["extra"], tp + counts["missed"]
        scores[kind] = {
            "original": metrics(tp, *totals),
            "without_unlinked": metrics(tp - withheld, *totals),
        }
    return {"review": flags, "scores": scores}


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "reports/v13/window13"
    records = json.loads((folder / "guard.json").read_text())["yolox"]["development"][
        "cases"
    ]
    result = audit(records, json.loads((folder / "residuals.json").read_text()))
    (folder / "support_audit.json").write_text(json.dumps(result, indent=2))
    print(result["review"])
    for kind in ("all", "presence", "crossing"):
        print(kind, result["scores"][kind])
