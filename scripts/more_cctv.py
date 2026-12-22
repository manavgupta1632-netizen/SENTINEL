"""Additional local API checks. Run python -m scripts.more_cctv [scene ...]."""

import json
import sys
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from fastapi.testclient import TestClient
from backend.app.services.evaluation import event_metrics

from scripts.cctv import DATA, ROOT, Spatial, Writer, analyze, create, frames, shape
from scripts.cctv_sources import BASE, fetch

FOLDER = DATA / "extra"
SAMPLE = "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/vtest.avi"
CASES = {
    "Meet_WalkTogether2": (
        1,
        "mwt2gt",
        95,
        [
            shape("Line", "line", 130, 185, 335, 185),
            shape("Strip", "fence", 210, 110, 260, 260),
        ],
    ),
    "Walk2": (
        1,
        "wk2gt",
        125,
        [
            shape("Line", "line", 130, 255, 315, 255),
            shape("Far", "zone", 65, 40, 145, 115, 2),
        ],
    ),
    "Meet_WalkSplit": (
        1,
        "mws1gt",
        125,
        [
            shape("Line", "line", 105, 130, 105, 245),
            shape("Waiting", "zone", 40, 148, 160, 230, 2),
            shape("Strip", "fence", 140, 198, 300, 233),
        ],
    ),
    "TwoEnterShop1front": (
        2,
        "f2es1gt",
        125,
        [
            shape("Far", "zone", 135, 42, 230, 125, 2),
            shape("Line", "line", 175, 30, 175, 145),
        ],
    ),
    "TwoEnterShop1cor": (
        2,
        "c2es1gt",
        150,
        [
            shape("Waiting", "zone", 110, 220, 285, 288, 3),
            shape("Line", "line", 330, 180, 330, 288),
        ],
    ),
    "Meet_Crowd": (
        1,
        "mc1gt",
        120,
        [
            shape("Line", "line", 0, 170, 384, 170),
            shape("Hall", "zone", 65, 85, 320, 260, 2),
        ],
    ),
    "vtest": (
        0,
        None,
        80,
        [
            shape("Line", "line", 192, 0, 192, 288),
            shape("Strip", "fence", 130, 70, 180, 270),
        ],
    ),
}


def prepare(name):
    series, label, limit, regions = CASES[name]
    zones = regions + [shape("Control", "zone", 0, 0, 30, 24, 2)]
    if label:
        base = f"{BASE}{series}/{name}/"
        fetch(base + label + ".xml", f"extra/{label}.xml")
        fetch(base + name + ".mpg", f"extra/{name}.mpg", (0, 1599999))
        source = FOLDER / (name + ".mpg")
        labels = {
            int(f.get("number")): f
            for f in ElementTree.parse(FOLDER / (label + ".xml")).findall("frame")
        }
    else:
        fetch(SAMPLE, "extra/vtest-prefix.avi", (0, 1499999))
        source = FOLDER / "vtest-prefix.avi"
    clip = FOLDER / (name + "-test.mp4")
    engine = Spatial(zones, movement=True)
    writer = Writer(clip)
    reference = [] if label else None
    count = 0
    try:
        for i, (t, img) in enumerate(islice(frames(source), limit)):
            # CAVIAR labels use a fixed 25 Hz grid. MPEG headers have duplicate PTS.
            if label:
                t = i / 25
            writer.add(t, img)
            count += 1
            if label:
                if img.shape[:2] != (288, 384):
                    raise ValueError(f"Unexpected alignment at {name} {i} {t}")
                for obj in labels[i].findall("objectlist/object"):
                    box = obj.find("box")
                    x, y, h = (float(box.get(k)) for k in ("xc", "yc", "h"))
                    for event in engine.update(
                        int(obj.get("id")), t, (x / 384, (y + h / 2) / 288)
                    ):
                        reference.append([event.zone, event.kind, round(t, 2)])
    finally:
        writer.close()
    if count != limit:
        raise ValueError(f"{name} only has {count} frames")
    info = dict(
        source=base + name + ".mpg" if label else SAMPLE,
        zones=[z.model_dump() for z in zones],
        reference=reference,
    )
    clip.with_suffix(".json").write_text(json.dumps(info, indent=2))
    return clip, zones, reference


def run(name):
    clip, zones, reference = prepare(name)
    print(name, "reference", reference, flush=True)
    with TemporaryDirectory() as tmp, TestClient(create(Path(tmp))) as client:
        report = analyze(client, name, clip, zones)
    if report["frames"] != CASES[name][2]:
        raise ValueError(report)
    report["reference"] = reference
    print(name, report["frames"], report["observed"], flush=True)
    folder = ROOT / "reports" / "extra"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (name + ".json")).write_text(json.dumps(report, indent=2))


def summarize():
    """Match only annotated scenes. The OpenCV sample is an unscored smoke test."""
    folder = ROOT / "reports" / "extra"
    truth, observed = [], []
    for scene, (_, label, size, _) in CASES.items():
        if not label:
            continue
        report = json.loads((folder / (scene + ".json")).read_text())
        if report["frames"] != size:
            raise ValueError(scene)
        for key, items in [("reference", truth), ("observed", observed)]:
            items.extend(
                dict(scene=scene, zone=z, kind=k, time=t) for z, k, t in report[key]
            )
    summary = {"all": event_metrics(truth, observed, None)}
    for kind in sorted({e["kind"] for e in truth + observed}):
        summary[kind] = event_metrics(
            [e for e in truth if e["kind"] == kind],
            [e for e in observed if e["kind"] == kind],
            None,
        )
    (folder / "summary.json").write_text(json.dumps(summary, indent=2))
    print(summary["all"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--summary"]:
        summarize()
        sys.exit()
    for scene in sys.argv[1:] or CASES:
        run(scene)
    if not sys.argv[1:]:
        summarize()
