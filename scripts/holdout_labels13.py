"""Read original MOT annotations without using any detections."""

import csv
import configparser
from zipfile import ZipFile
from collections import defaultdict
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/holdout13"
OUT = ROOT / "reports/v13/holdout"
HASHES = {
    "MOT20-05.mp4": "e5d1099517a3d5fe8cded2035fce54ff641171b3be5b97cfcb774db90a64bc8e",
    "MOT20-02.mp4": "84b7a7d240522c82b24078de1c3084561b604f0360cec8a0e48d1b2ac06276de",
    "MOT17-09.mp4": "44472faa5643b173fa9b0d4837d3018cd1f5c4a3f13ab4bc9f865cf552022f9d",
    "MOT20-01.mp4": "0105c42857c50f73c6ec50d3456f9bb8a04cbe45944bf7bbc3c77dc755feeae8",
    "MOT20-03.mp4": "a93dc3d6ef9d3f897db2dd493e96f3077ad7b6edc31225fefd5f4d204b9faba3",
    "MOT20Labels.zip": "95decf629c332f80ace18024bf876996e6be89908ec593f05cda000270d6d9ad",
    "MOT17Labels.zip": "0aa79322e91583369f42f17c4d79a0b145380d8732487bba59272048dc82b2b9",
}


def paths(scene):
    if scene.startswith("MOT17"):
        root = ROOT / "datasets/mot17"
        return (
            root / "MOT17Labels.zip",
            f"train/{scene}-FRCNN/",
            DATA / (scene + ".mp4")
            if scene == "MOT17-09"
            else root / (scene[-2:] + ".mp4"),
        )
    return (
        DATA / "MOT20Labels.zip",
        f"MOT20Labels/train/{scene}/",
        DATA / (scene + ".mp4"),
    )


def read(scene, w, h, n, fps):
    archive, prefix, _ = paths(scene)
    labels = [{} for _ in range(n)]
    vis = {}
    with ZipFile(archive) as z:
        cfg = configparser.ConfigParser()
        cfg.read_string(z.read(prefix + "seqinfo.ini").decode())
        info = cfg["Sequence"]
        if int(info["frameRate"]) != fps or int(info["seqLength"]) < n:
            raise ValueError("Invalid rate or length")
        ow, oh = int(info["imWidth"]), int(info["imHeight"])
        with z.open(prefix + "gt/gt.txt") as source:
            for row in csv.reader(line.decode() for line in source):
                f, k, x, y, bx, by, valid, kind = map(int, row[:8])
                if not 1 <= f <= n or valid != 1 or kind != 1:
                    continue
                l = max(0, x - 1) * w / ow
                r = min(ow, x - 1 + bx) * w / ow
                top = max(0, y - 1) * h / oh
                bot = min(oh, y - 1 + by) * h / oh
                if r <= l or bot <= top:
                    continue
                if k in labels[f - 1]:
                    raise ValueError("Duplicate annotation")
                labels[f - 1][k] = (l, top, r, bot)
                vis[f - 1, k] = float(row[8])
    return labels, vis


def intervals(labels, w):
    inside = defaultdict(list)
    for f, rows in enumerate(labels):
        for k, (l, _, r, _) in rows.items():
            if 0.3 * w < (l + r) / 2 < 0.7 * w:
                inside[k].append(f)
    result = defaultdict(list)
    for k, frames in inside.items():
        for _, group in groupby(enumerate(frames), lambda x: x[1] - x[0]):
            values = [v for _, v in group]
            result[k].append((values[0], values[-1]))
    return result
