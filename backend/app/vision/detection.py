from typing import Protocol
from dataclasses import dataclass
import cv2
import numpy as np
import onnxruntime as ort
from ..core.settings import ROOT, Config


@dataclass(frozen=True)
class Box:
    xyxy: tuple[int, int, int, int]
    score: float
    id: int = 0

    def foot(self, w, h):
        x, y, r, b = self.xyxy
        return ((x + r) / (2 * w), b / h)


class Detector(Protocol):
    def detect(self, image: np.ndarray) -> list[Box]: ...


class YoloX:
    def __init__(self, c: Config):
        p = (ROOT / c.model).resolve()
        if (
            not p.is_relative_to(ROOT / "weights")
            or p.suffix != ".onnx"
            or not p.is_file()
        ):
            raise ValueError("Missing ONNX weights. Run python scripts/model.py")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.net = ort.InferenceSession(
            str(p), opts, providers=["CPUExecutionProvider"]
        )
        self.config = c
        self.grid = np.concatenate(
            [
                np.indices((640 // s, 640 // s))[::-1].reshape(2, -1).T
                for s in (8, 16, 32)
            ]
        )
        self.stride = np.repeat([8, 16, 32], [6400, 1600, 400])[:, None]

    def detect(self, image):
        return self.analyze(image)[0]

    def analyze(self, image, objects=False, *, tracking=False):
        from .objects import KNIFE, THRESHOLD

        h, w = image.shape[:2]
        scale = min(640, self.config.resolution) / max(h, w)
        a = np.full((640, 640, 3), 114, np.uint8)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        a[:nh, :nw] = cv2.resize(image, (nw, nh))
        d = self.net.run(
            None,
            {self.net.get_inputs()[0].name: cv2.dnn.blobFromImage(a, swapRB=False)},
        )[0][0]
        if d.shape != (8400, 85):
            raise ValueError("Expected COCO YOLOX 640 raw output")
        # ByteTrack can match weaker boxes to existing tracks. The configured
        # activation threshold still gates new IDs and standalone detections.
        minimum = 0.1 if tracking else self.config.confidence
        people = self.decode(d, w, h, scale, 0, minimum)
        candidates = self.decode(d, w, h, scale, KNIFE, THRESHOLD) if objects else []
        return people, candidates

    def decode(self, d, w, h, scale, channel, threshold):
        scores = d[:, 4] * d[:, 5 + channel]
        m = scores >= threshold
        if not m.any():
            return []
        center = (d[m, :2] + self.grid[m]) * self.stride[m] / scale
        size = np.exp(d[m, 2:4]) * self.stride[m] / scale
        boxes = np.c_[center - size / 2, size]
        result = []
        for i in cv2.dnn.NMSBoxes(boxes.tolist(), scores[m].tolist(), 0.0, 0.45):
            x, y, bw, bh = boxes[i]
            xy = tuple(map(int, np.clip([x, y, x + bw, y + bh], 0, [w, h, w, h])))
            if xy[2] > xy[0] and xy[3] > xy[1]:
                result.append(Box(xy, float(scores[m][i])))
        return result


class Synthetic:
    def detect(self, image):
        x, y, w, h = cv2.boundingRect(cv2.inRange(image, (0, 175, 80), (115, 255, 185)))
        return [Box((x, y, x + w, y + h), 1.0)] if w else []


def draw(image, boxes, trails=None):
    for box in boxes:
        x, y, r, b = box.xyxy
        cv2.rectangle(image, (x, y), (r, b), (178, 240, 60), 2)
        cv2.putText(
            image,
            f"#{box.id} {box.score:.0%}",
            (x, max(18, y - 6)),
            0,
            0.5,
            (178, 240, 60),
            2,
        )
        if trails and box.id in trails:
            cv2.polylines(
                image, [np.array(trails[box.id], np.int32)], False, (40, 180, 255), 2
            )
    return image
