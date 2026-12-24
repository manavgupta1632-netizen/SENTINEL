"""Read local scores and box caches only. No inference, training or media upload."""

import json
from collections import Counter, defaultdict
from scripts.audit13 import DEST, FROZEN, OUT, annotations
from scripts.screen13 import cache
from scripts.assets13 import MODELS
from backend.app.services.evaluation import iou
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone


def key(row):
    return tuple(row[k] for k in ("scene", "zone", "kind", "expected"))


def coverage(reports):
    """Keep simultaneous events as counts because reference IDs are not scored."""
    totals = None
    most = Counter()
    for report in reports:
        cases = report["development"]["cases"]
        counts = Counter(key(r) for r in cases if r["expected"] is not None)
        if totals is not None and counts != totals:
            raise ValueError("Inconsistent reference events")
        totals = counts
        most |= Counter(key(r) for r in cases if r["status"] == "matched")
    if not totals:
        raise ValueError("No development cases")
    missed = totals - most
    return dict(
        references=totals.total(),
        configurations=len(reports),
        unmatched_in_every_run=missed.total(),
        by_kind=dict(sum_counts(missed)),
        gaps=[
            dict(scene=s, zone=z, kind=k, time=t, missing=n)
            for (s, z, k, t), n in missed.items()
        ],
    )


def sum_counts(missed):
    counts = Counter()
    for (_, _, kind, _), count in missed.items():
        counts[kind] += count
    return counts


def classify(height):
    if height < 40:
        return "under40"
    return "40to79" if height < 80 else "80plus"


def gap_sizes(rows, gaps):
    """Join only exact reference time/region/type matches, without guessing identities."""
    sizes = defaultdict(list)
    for scene, row in rows.items():
        engine = Spatial([Zone.model_validate(z) for z in row["zones"]], movement=True)
        # Frozen entry times predate the current near-edge confirmation delay.
        last = {}
        for _, i, _, (l, top, r, bottom), track, _ in annotations(scene, row["frames"]):
            foot = ((l + r) / 768, bottom / 288)
            for zone, geometry in engine.regions:
                if zone.kind != "zone":
                    continue
                side = geometry.side(foot)
                if side is None:
                    continue
                prior, frame = last.get((track, zone.name), (None, -100))
                if prior is False and side and i - frame <= 25:
                    sizes[scene, zone.name, "entry", i / 25].append(bottom - top)
                last[track, zone.name] = side, i
            for event in engine.update(int(track), i / 25, foot):
                if event.kind == "entry":
                    continue
                sizes[scene, event.zone, event.kind, round(event.time, 2)].append(
                    bottom - top
                )
    stats = Counter()
    for gap in gaps:
        heights = sizes[gap["scene"], gap["zone"], gap["kind"], gap["time"]]
        n = gap["missing"]
        if len(heights) != n:
            stats["ambiguous_or_unmatched"] += n
            continue
        gap["reference_heights_px"] = sorted(heights)
        stats.update(classify(h) for h in heights)
    return stats


def support(rows, model):
    """Any overlapping detection is evidence of coverage, even without a track.
    A single prediction can support multiple annotations. This is not recall.
    """
    if model != "yolox" and model not in MODELS:
        raise ValueError("Unknown checkpoint")
    stats = defaultdict(Counter)
    for scene, row in rows.items():
        path = OUT / f"yolox-{scene}.json" if model == "yolox" else cache(model, scene)
        record = json.loads(path.read_text())
        if (
            record["hash"] != row["hash"]
            or len(record["frames"]) != row["frames"]
            or (model != "yolox" and record["model"] != MODELS[model][1])
        ):
            raise ValueError(scene)
        for _, i, _, xy, _, _ in annotations(scene, row["frames"]):
            group = stats[classify(xy[3] - xy[1])]
            boxes = record["frames"][i][1]
            best = max(
                (score for box, score in boxes if iou(xy, box) >= 0.5), default=0
            )
            group["labelled"] += 1
            group["supported_at_010"] += int(best >= 0.10)
            group["supported_at_045"] += int(best >= 0.45)
    return stats


def main():
    reports = [json.loads(p.read_text()) for p in sorted(DEST.glob("score-*.json"))]
    result = coverage(reports)
    rows = json.loads(FROZEN.read_text())
    result["missed_event_sizes"] = gap_sizes(rows, result["gaps"])
    result["box_support"] = {
        model: support(rows, model) for model in sorted({r["model"] for r in reports})
    }
    (DEST / "coverage.json").write_text(json.dumps(result, indent=2))
    print({k: v for k, v in result.items() if k != "gaps"})


if __name__ == "__main__":
    main()
