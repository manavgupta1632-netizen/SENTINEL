"""Explicit one-time download. Never perform network IO during analysis."""

from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256

URL = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx"
DIGEST = "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"
if __name__ == "__main__":
    path = Path("weights/yolox.onnx")
    data = path.read_bytes() if path.exists() else urlopen(URL, timeout=180).read()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected model checksum")
    if not path.exists():
        path.write_bytes(data)
    print("Verified", path)
