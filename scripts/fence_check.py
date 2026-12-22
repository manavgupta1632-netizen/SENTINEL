"""Local fence-region review on the three published Fence_Security samples."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from scripts.cctv import ROOT, Writer, analyze, create, frames, shape

FOLDER = ROOT / "datasets/fence"
OUT = ROOT / "reports/fence"
# Coordinates in the 270 x 160 preview. Fixed before inspecting predictions.
BANDS = [(35, 56, 229, 106), (10, 40, 257, 119), (28, 30, 245, 99)]


def run(i, step=4):
    name = "Test_sample" + (str(i) if i else "")
    src = FOLDER / (name + ".mov")
    x, y, r, b = BANDS[i]
    region = shape(
        "Fence", "fence", x * 384 / 270, y * 288 / 160, r * 384 / 270, b * 288 / 160
    )
    control = shape("Control", "zone", 355, 0, 384, 25, 2)
    zones = [region, control]
    count = 0
    if step == 1:
        clip = src
    else:
        clip = src.with_name(name + "-review.mp4")
        writer = Writer(clip)
        try:
            for n, (t, img) in enumerate(frames(src)):
                if n % step == 0:
                    writer.add(t, img)
                    count += 1
        finally:
            writer.close()
    print(clip.name, count, flush=True)
    with TemporaryDirectory() as tmp, TestClient(create(Path(tmp))) as client:
        result = analyze(client, name, clip, zones)
        result["events"] = [
            {k: e.get(k) for k in ("time", "kind", "track", "explanation")}
            for e in client.get("/api/events").json()[::-1]
        ]
    if count and result["frames"] != count:
        raise ValueError(result["frames"])
    result.update(zones=[z.model_dump() for z in zones], stride=step)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (clip.stem + ".json")).write_text(json.dumps(result, indent=2))
    print(clip.name, result["frames"], result["observed"], flush=True)


if __name__ == "__main__":
    for index in (0, 2, 1):
        run(index)
