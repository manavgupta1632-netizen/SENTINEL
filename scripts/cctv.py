"""Run isolated CAVIAR regression excerpts with annotated tracks for comparison."""

from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from xml.etree import ElementTree
import json
import logging

logging.getLogger("httpx").setLevel(logging.WARNING)
from fastapi.testclient import TestClient
from backend.app.api.main import create
from backend.app.core.settings import ROOT
from backend.app.services.video import frames
from backend.app.services.output import Writer
from backend.app.schemas.zone import Zone
from backend.app.rules.engine import Spatial

DATA = ROOT / "datasets/cctv"


def shape(name, kind, x, y, r, b, dwell=30):
    vertices = [(x, y), (r, b)] if kind == "line" else [(x, y), (r, y), (r, b), (x, b)]
    return Zone(
        name=name,
        kind=kind,
        dwell=dwell,
        points=[(i / 384, j / 288) for i, j in vertices],
    )


CASES = {
    "Walk1": ("wk1gt", 48, 93, [shape("Virtual border", "line", 150, 190, 270, 190)]),
    "Browse2": ("br2gt", 50, 105, [shape("Fence strip", "fence", 125, 172, 265, 201)]),
    "Browse2Stop": (
        "br2gt",
        528,
        688,
        [shape("Reading", "zone", 265, 79, 350, 156, 3)],
    ),
    "OneLeaveShopReenter1front": (
        "folsr1gt",
        85,
        335,
        [
            shape("Restricted", "zone", 217, 125, 269, 205),
            shape("Dwell", "zone", 160, 116, 264, 210, 3),
        ],
    ),
}


def produce(name, dest):
    label, lo, hi, zones = CASES[name]
    reference = ElementTree.parse(DATA / f"ref-{label}.xml").getroot()
    engine = Spatial(zones, movement=True)
    expected = []
    writer = Writer(dest)
    count = 0
    source = DATA / f"ref-{name}.mpg"
    if name == "OneLeaveShopReenter1front" and (DATA / "whole-shop.mpg").exists():
        source = DATA / "whole-shop.mpg"
    offset = 0
    if name == "Browse2Stop":
        source = DATA / "Browse2-6000000.part"
        offset = 528  # MPEG timestamp 21.3597; after the first 0.2397 s offset at 25 Hz
    try:
        for i, (t, image) in enumerate(frames(source), offset):
            if i < lo:
                continue
            if i >= hi:
                break
            if i == lo:
                origin = t
            pts = t - origin
            writer.add(pts, image)
            count += 1
            f = reference.find(f"frame[@number='{i}']")
            for obj in f.findall("objectlist/object"):
                box = obj.find("box")
                x, y, h = (float(box.get(a)) for a in ("xc", "yc", "h"))
                for e in engine.update(
                    int(obj.get("id")), pts, (x / 384, (y + h / 2) / 288)
                ):
                    expected.append([e.zone, e.kind, round(e.time, 2)])
    finally:
        writer.close()
    if count != hi - lo:
        raise ValueError(
            f"{name} needs frames through {hi - 1}. Found {count} frames in requested interval."
        )
    return expected


def analyze(c, name, path, zones=None):
    v = c.post("/api/videos", files={"file": (path.name, path.read_bytes())})
    v.raise_for_status()
    prefix = "/api/videos/" + v.json()["id"]
    for zone in CASES[name][-1] if zones is None else zones:
        c.post(prefix + "/zones", json=zone.model_dump()).raise_for_status()
    r = c.post(prefix + "/sessions?knife_review=true")
    r.raise_for_status()
    sid = r.json()["id"]
    # Allow the machine to sleep between polls without consuming the stall budget.
    last = -1
    stalled = 0
    while stalled < 300:
        state = c.get("/api/sessions/" + sid).json()
        if state["status"] != "running":
            break
        stalled = stalled + 1 if last == state["frames"] else 0
        last = state["frames"]
        sleep(0.35)
    if state["status"] != "completed":
        raise RuntimeError(state)
    events = c.get("/api/events?session=" + sid).json()[::-1]
    for e in events:
        if e["status"] != "pending" or not c.get(
            f"/api/events/{e['id']}/evidence"
        ).content.startswith(b"\xff\xd8"):
            raise RuntimeError("Invalid review or snapshot")
    c.get("/api/sessions/" + sid + "/output").raise_for_status()
    return dict(
        frames=state["frames"],
        observed=[[e["zone"], e["kind"], round(e["time"], 2)] for e in events],
    )


def export_examples():
    """Keep the exact source windows and geometry available for local replay."""
    folder = DATA / "excerpts"
    folder.mkdir(exist_ok=True)
    for name, (_, lo, hi, zones) in CASES.items():
        clip = folder / (name + ".mp4")
        reference = produce(name, clip)
        if sum(1 for _ in frames(clip)) != hi - lo:
            raise ValueError(f"Incomplete clip: {name}")
        (folder / (name + ".json")).write_text(
            json.dumps(
                {
                    "source": "EC Funded CAVIAR project/IST 2001 37540, https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/",
                    "license": "CC BY-SA, excerpt transcoded to H.264 without audio",
                    "frames": [lo, hi - 1],
                    "zones": [z.model_dump() for z in zones],
                    "reference": reference,
                },
                indent=2,
            )
        )
        print(clip, hi - lo, flush=True)
    (folder / "Browse2Stop-source.mpg").write_bytes(
        (DATA / "Browse2-6000000.part").read_bytes()
    )


def run(names):
    report = {}
    with TemporaryDirectory() as tmp, TestClient(create(Path(tmp))) as c:
        for name in names:
            path = Path(tmp) / (name + ".mp4")
            reference = produce(name, path)
            print(name, "reference", reference, flush=True)
            results = analyze(c, name, path)
            print(name, results, flush=True)
            report[name] = dict(reference=reference, **results)
            if name == "Browse2Stop":
                original = Path(tmp) / "Browse2Stop-source.mpg"
                original.write_bytes((DATA / "Browse2-6000000.part").read_bytes())
                source_result = analyze(c, name, original)
                print("Original MPEG", source_result, flush=True)
                report[name]["original_mpeg"] = source_result
    return report


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--export"]:
        export_examples()
        sys.exit()
    result = run(sys.argv[1:] or CASES.keys())
    (ROOT / "reports/cctv.json").write_text(json.dumps(result, indent=2))
