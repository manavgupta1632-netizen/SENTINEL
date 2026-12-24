"""Opt-in download of public inputs only. Never transmits local recordings."""

from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import urlopen
from scripts.cctv_sources import fetch, BASE

WEIGHTS = Path(__file__).resolve().parents[1] / "weights"
MODELS = {
    "yolox_m": (
        "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_m.onnx",
        "21ff6cfdeb53b013bac2249599e55f00bff3cfdfdab37ed7a4620818c1d15b3f",
    ),
    "yolo11s": (
        "https://huggingface.co/mobilint/YOLO11s/resolve/7612b9ec00f2b934874036a11662edf64682bc3d/yolo11s.onnx",
        "2b5dd28d7482c98253178abb0f7e8b178206b3b4ef840673d4633728c502e1f6",
    ),
    "yolov8s": (
        "https://huggingface.co/mobilint/YOLOv8s/resolve/d5830d9c376ea2e0333c731b7036efed1518e925/yolov8s.onnx",
        "2b95d0e14f242cb2208fe5132462fc642f62d14657eb4e0252fb09112a219f21",
    ),
    "yolov8n": (
        "https://huggingface.co/mobilint/YOLOv8n/resolve/d39c9254ebe3d8fc057e6f07e09f2b34ac5ce37d/yolov8n.onnx",
        "7c535d68ea6e1ab58525e8e9d5b880a6424b3bb0f47276639aa037e394b70e72",
    ),
}


def obtain(name):
    url, expected = MODELS[name]
    dest = WEIGHTS / f"{name}.onnx"
    if not dest.exists():
        with urlopen(url, timeout=360) as stream:
            data = stream.read()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected download for {name}")
        with dest.open("xb") as out:
            out.write(data)
    if sha256(dest.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Changed checkpoint {name}")
    print(name, "verified")


if __name__ == "__main__":
    for model in sys.argv[1:] or ["yolox_m", "yolo11s", "yolov8s"]:
        obtain(model)
    base = BASE + "1/Browse3/"
    fetch(base + "br3gt.xml", "v13/br3gt.xml")
    fetch(base + "Browse3.mpg", "v13/Browse3.mpg", (0, 1599999))
