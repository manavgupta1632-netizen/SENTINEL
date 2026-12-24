"""Check size and visibility of detector-limited visits from the local audit."""

from pathlib import Path
import csv
import json
from statistics import median
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    audit = json.loads((ROOT / "reports/v13/mot17/misses.json").read_text())
    samples = []
    with ZipFile(ROOT / "datasets/mot17/MOT17Labels.zip") as archive:
        for scene, rows in audit["scenes"].items():
            lines = archive.read(f"train/MOT17-{scene}-FRCNN/gt/gt.txt")
            # Convert original annotation height to the half-resolution video.
            gt = {
                (int(r[0]) - 1, int(r[1])): (float(r[5]) / 2, float(r[8]))
                for r in csv.reader(lines.decode().splitlines())
            }
            for row in rows:
                if row["reason"] != "insufficient detector overlap":
                    continue
                end = row["frame"]
                heights, visible = zip(
                    *(gt[f, row["reference"]] for f in range(end - 60, end + 1))
                )
                samples.append((median(heights), median(visible)))
    print("Detector-limited visits", len(samples))
    print("Median height under 80 px", sum(h < 80 for h, _ in samples))
    print("Median visibility under 50%", sum(v < 0.5 for _, v in samples))
    print("Either", sum(h < 80 or v < 0.5 for h, v in samples))


if __name__ == "__main__":
    main()
