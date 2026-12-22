"""Post-selection check using separate recordings of the same CAVIAR lobby."""

from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import islice
import json
from xml.etree import ElementTree
from fastapi.testclient import TestClient
from scripts.cctv import DATA, ROOT, Writer, frames, create, analyze, shape
from backend.app.services.evaluation import event_metrics

folder = DATA / "holdout"
zones = [
    shape("Lobby line", "line", 130, 220, 340, 220),
    shape("Test strip", "fence", 115, 200, 335, 245),
]


def run(name, label):
    source = folder / (name + ".mpg")
    clip = source.with_suffix(".mp4")
    writer = Writer(clip)
    try:
        for i, (_, image) in enumerate(islice(frames(source), 120)):
            writer.add(i / 25, image)
    finally:
        writer.close()
    # Independent directional test on the supplied XML coordinates.
    truth = []
    prev = {}
    labels = ElementTree.parse(folder / (label + ".xml")).findall("frame")
    for i in range(120):
        assert int(labels[i].get("number")) == i
        for obj in labels[i].findall("objectlist/object"):
            x, y, h = (float(obj.find("box").get(k)) for k in ("xc", "yc", "h"))
            foot = y + h / 2
            key = obj.get("id")
            if key in prev and prev[key][0] == i - 1:
                old = prev[key][1]
                for z, k, b, l, r in [
                    ("Lobby line", "crossing", 220, 130, 340),
                    ("Test strip", "fence entry", 245, 115, 335),
                    ("Test strip", "fence exit", 200, 115, 335),
                ]:
                    if l < x < r and old >= b > foot:
                        truth.append([z, k, i / 25])
            prev[key] = i, foot
    print(name, truth, flush=True)
    with TemporaryDirectory() as tmp, TestClient(create(Path(tmp))) as c:
        result = analyze(c, name, clip, zones)
        assert result["frames"] == 120
        assert all(e["timeline"] for e in c.get("/api/incidents").json())

    def items(rows):
        return [dict(scene=name, zone=z, kind=k, time=t) for z, k, t in rows]

    result["reference"] = truth
    result["metrics"] = event_metrics(items(truth), items(result["observed"]), None)
    print(result, flush=True)
    dest = ROOT / "reports/reliability"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (name + ".json")).write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    run("Walk3", "wk3gt")
    run("Meet_WalkTogether1", "mwt1gt")
