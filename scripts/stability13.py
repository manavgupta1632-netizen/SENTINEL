"""Paired, cached ablations of focus tracking, scene scale and visit timing."""

import json
from collections import Counter
from statistics import mean
from scripts.occlusion13 import (
    audit,
    Focus,
    TrackFusion,
    OUT,
    REGION,
    LENGTH,
    defaults,
    scores,
)


def compare(name):
    scenes = {}
    groups = {}
    for scene in LENGTH:
        focus = Focus(
            REGION,
            0.45,
            False,
            perspective=name in ("perspective", "combined"),
            occlusion=name in ("occlusion", "combined"),
        )
        fusion = TrackFusion(
            defaults().track_buffer, occlusion=name in ("occlusion", "combined")
        )
        r = audit(scene, focus, fusion, timing=name in ("timing", "combined"))
        scenes[scene] = r
        for k, v in r["groups"].items():
            groups.setdefault(k, Counter()).update(v)
    visits = [v for r in scenes.values() for v in r["visits"]]
    matches = [v for v in visits if v["matched"]]
    extras = [v for r in scenes.values() for v in r["extras"]]
    summary = dict(
        groups=groups,
        events=scores(len(matches), len(matches) + len(extras), len(visits)),
        detected=scores(
            groups["all"]["detected"],
            sum(r["predicted"] for r in scenes.values()),
            groups["all"]["total"],
        ),
        switches=sum(r["tracking"]["switches"] for r in scenes.values()),
        tracked_fp=sum(r["tracking"]["fp"] for r in scenes.values()),
        timing_errors=sum(v["reason"] == "outside timing window" for v in extras),
        mae_seconds=mean(abs(v["seconds"] - v["observed"]) for v in matches)
        if matches
        else None,
    )
    (OUT / f"stability-{name}.json").write_text(
        json.dumps(dict(scenes=scenes, summary=summary), indent=2)
    )
    print(
        name,
        summary["events"],
        summary["switches"],
        groups["small_partial"],
        summary["timing_errors"],
        summary["mae_seconds"],
        flush=True,
    )


if __name__ == "__main__":
    import argparse

    modes = ["baseline", "occlusion", "perspective", "timing", "combined"]
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", choices=modes)
    mode = parser.parse_args().mode
    for name in [mode] if mode else modes:
        compare(name)
