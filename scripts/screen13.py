"""Local development screen. Separate cached predictions by clip and checkpoint."""

import sys
import json
import hashlib
import time
from itertools import islice
from xml.etree import ElementTree
from scripts.audit13 import DEST, DATA, FROZEN, ROOT, Spatial
from scripts.cctv import shape, frames
from backend.app.vision.detection import YoloX
from backend.app.core.settings import defaults


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inputs():
    rows = json.loads(FROZEN.read_text())
    for row in rows.values():
        row["file"] = DATA / "extra" / row["path"]
        row["split"] = "development"
    zones = [
        shape("Lobby", "zone", 49, 160, 120, 246, 3),
        shape("Line", "line", 135, 219, 300, 219),
        shape("Strip", "fence", 115, 200, 335, 245),
    ]
    for name, folder, label, limit in [
        ("Browse3", "v13", "br3gt", 120),
        ("Walk3", "holdout", "wk3gt", 120),
        ("Meet_WalkTogether1", "holdout", "mwt1gt", 120),
    ]:
        path = DATA / folder / (name + (".mpg" if folder == "v13" else ".mp4"))
        engine = Spatial(zones, movement=True)
        ref = []
        labels = ElementTree.parse(path.with_name(label + ".xml")).findall("frame")
        for i in range(limit):
            if int(labels[i].get("number")) != i:
                raise ValueError(name)
            for obj in labels[i].findall("objectlist/object"):
                x, y, h = [float(obj.find("box").get(k)) for k in ("xc", "yc", "h")]
                ref.extend(
                    (e.zone, e.kind, e.time)
                    for e in engine.update(
                        int(obj.get("id")), i / 25, (x / 384, (y + h / 2) / 288)
                    )
                )
        rows[name] = dict(
            split="validation",
            file=path,
            hash=digest(path),
            frames=limit,
            zones=[z.model_dump() for z in zones],
            reference=ref,
        )
    return rows


def cache(model, name):
    return DEST / f"{model}-{name}.json"


def extract(model, rows):
    c = defaults().model_copy(update={"model": f"weights/{model}.onnx"})
    sha = digest(ROOT / c.model)
    detector = YoloX(c)
    for name, row in rows.items():
        if digest(row["file"]) != row["hash"]:
            raise ValueError(name)
        dest = cache(model, name)
        if dest.exists():
            record = json.loads(dest.read_text())
            if (
                record["model"] == sha
                and record["hash"] == row["hash"]
                and len(record["frames"]) == row["frames"]
            ):
                continue
        records = []
        elapsed = 0
        for i, (_, image) in enumerate(islice(frames(row["file"]), row["frames"])):
            if image.shape[:2] != (288, 384):
                raise ValueError("Frame size mismatch")
            start = time.perf_counter()
            det = detector.analyze(image, tracking=True)[0]
            elapsed += time.perf_counter() - start
            records.append([i / 25, [[b.xyxy, b.score] for b in det]])
        if len(records) != row["frames"]:
            raise ValueError(name)
        temp = dest.with_suffix(".tmp")
        temp.write_text(
            json.dumps(
                dict(hash=row["hash"], model=sha, frames=records, seconds=elapsed)
            )
        )
        temp.replace(dest)
        print(model, name, len(records), round(elapsed, 2), flush=True)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    rows = inputs()
    print([(k, len(r["reference"])) for k, r in rows.items()], flush=True)
    for model in sys.argv[1:]:
        extract(model, rows)
