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
    adaptive: bool = False
    corroborated: bool = False
    recovery_only: bool = False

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
        opts.intra_op_num_threads = c.inference_threads
        opts.inter_op_num_threads = 1
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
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
        modern = self.config.model.replace("\\", "/").split("/")[-1] in (
            "yolov8s.onnx",
            "yolo11s.onnx",
            "yolov8n.onnx",
        )
        if modern and objects:
            raise ValueError(
                "Experimental object assessment unavailable for this detector"
            )
        scale = min(640, self.config.resolution) / max(h, w)
        a = np.full((640, 640, 3), 114, np.uint8)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        left, top = ((640 - nw) // 2, (640 - nh) // 2) if modern else (0, 0)
        a[top : top + nh, left : left + nw] = cv2.resize(image, (nw, nh))
        d = self.net.run(
            None,
            {
                self.net.get_inputs()[0].name: cv2.dnn.blobFromImage(
                    a, scalefactor=1 / 255 if modern else 1, swapRB=modern
                )
            },
        )[0][0]
        if modern:
            if d.shape != (84, 8400):
                raise ValueError("Expected COCO 640 output with 84 channels")
            m = d[4] >= (0.1 if tracking else self.config.confidence)
            xywh = d[:4, m].T.copy()
            xywh[:, :2] -= xywh[:, 2:] / 2 + [left, top]
            return suppress(xywh / scale, d[4, m], w, h), []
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
        return suppress(boxes, scores[m], w, h)


def suppress(boxes, scores, w, h):
    result = []
    for i in cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(), 0.0, 0.45):
        x, y, bw, bh = boxes[i]
        xy = tuple(map(int, np.clip([x, y, x + bw, y + bh], 0, [w, h, w, h])))
        if xy[2] > xy[0] and xy[3] > xy[1]:
            result.append(Box(xy, float(scores[i])))
    return result


class Synthetic:
    def detect(self, image):
        x, y, w, h = cv2.boundingRect(cv2.inRange(image, (0, 175, 80), (115, 255, 185)))
        return [Box((x, y, x + w, y + h), 1.0)] if w else []


def draw(image, boxes, trails=None, *, candidates=()):
    for proposal in candidates:
        x, y, r, b = proposal.xyxy
        cv2.rectangle(image, (x, y), (r, b), (50, 185, 245), 1)
        cv2.putText(
            image,
            f"? {proposal.score:.0%}",
            (x, max(13, y - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (50, 185, 245),
            1,
        )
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
