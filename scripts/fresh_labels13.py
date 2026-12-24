"""Unseen MOT20 label-only check. Fixed 30 s, center 40%, 5 Hz rule replay."""

from collections import Counter
import json
from scripts.holdout_labels13 import read, HASHES, paths, OUT
from scripts.holdout_cache13 import digest
from scripts.mot_long13 import Spatial, ZONES, Box


def replay(labels, w, h):
    engines = [Spatial(ZONES, min_coverage=0.8, edge_support=True) for _ in range(2)]
    events = [[], []]
    previous = {}
    changes = []
    for i, people in enumerate(labels):
        current = {}
        for key, xy in people.items():
            x = (xy[0] + xy[2]) / (2 * w)
            current[key] = 0.3 < x < 0.7
            if key in previous and previous[key] != current[key]:
                changes.append((key, i, "entry" if current[key] else "exit"))
        previous = current
        if i % 5:
            continue
        for guard, engine in enumerate(engines):
            engine.expire(i / 25)
            for key, xy in people.items():
                for event in engine.update(
                    key,
                    i / 25,
                    Box(xy, 1).foot(w, h),
                    width=(xy[2] - xy[0]) / w if guard else None,
                ):
                    if event.kind in ("entry", "exit"):
                        events[guard].append((key, i, event.kind))
    return dict(native=changes, original=events[0], guard=events[1])


if __name__ == "__main__":
    report = {}
    for name, width in [("MOT20-02", 1920), ("MOT20-05", 1654)]:
        archive, _, _ = paths(name)
        if digest(archive) != HASHES[archive.name]:
            raise ValueError("Unexpected labels")
        labels, _ = read(name, width, 1080, 750, 25)
        row = replay(labels, width, 1080)
        report[name] = row
        print(
            name,
            {k: dict(Counter(x[2] for x in v)) for k, v in row.items()},
            "removed",
            len(set(row["original"]) - set(row["guard"])),
            "added",
            len(set(row["guard"]) - set(row["original"])),
            flush=True,
        )
    OUT.mkdir(exist_ok=True)
    (OUT / "fresh_labels.json").write_text(json.dumps(report, indent=2))
