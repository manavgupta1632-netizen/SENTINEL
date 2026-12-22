"""Non-overlapping CAVIAR excerpts. Requires local CAVIAR prefixes."""

from xml.etree import ElementTree
from itertools import islice
import json
from scripts.fence_check import (
    OUT,
    Path,
    TemporaryDirectory,
    TestClient,
    create,
    frames,
    Writer,
    analyze,
    shape,
)
from scripts.cctv import DATA, Spatial

CHECKS = {
    "Browse1": (
        "check-br1gt",
        0,
        125,
        [
            shape("Lobby", "zone", 49, 160, 120, 246, 3),
            shape("Line", "line", 135, 219, 300, 219),
        ],
    ),
    "Walk1": (
        "ref-wk1gt",
        245,
        370,
        [
            shape("Line", "line", 97, 205, 320, 205),
            shape("Waiting", "zone", 20, 134, 84, 224, 3),
        ],
    ),
    "Browse2": (
        "ref-br2gt",
        375,
        505,
        [
            shape("Line", "line", 162, 40, 162, 166),
            shape("Strip", "fence", 137, 57, 213, 179),
        ],
    ),
}


def check(name):
    label, start, end, zones = CHECKS[name]
    root = ElementTree.parse(DATA / (label + ".xml"))
    labels = {int(f.get("number")): f for f in root.findall("frame")}
    clip = DATA / "extra" / (name + "-additional.mp4")
    engine = Spatial(zones, movement=True)
    ref = []
    writer = Writer(clip)
    try:
        for i, (_, img) in enumerate(
            islice(frames(DATA / ("ref-" + name + ".mpg")), start, end), start
        ):
            t = (i - start) / 25
            writer.add(t, img)
            for obj in labels[i].findall("objectlist/object"):
                x, y, h = [float(obj.find("box").get(k)) for k in ("xc", "yc", "h")]
                for e in engine.update(
                    int(obj.get("id")), t, (x / 384, (y + h / 2) / 288)
                ):
                    ref.append([e.zone, e.kind, round(t, 2)])
    finally:
        writer.close()
    print(name, ref, flush=True)
    with TemporaryDirectory() as tmp, TestClient(create(Path(tmp))) as client:
        report = analyze(client, name, clip, zones)
    assert report["frames"] == end - start
    print(name, report, flush=True)
    report.update(reference=ref, zones=[z.model_dump() for z in zones])
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / (clip.stem + ".json")).write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    for scene in CHECKS:
        check(scene)
