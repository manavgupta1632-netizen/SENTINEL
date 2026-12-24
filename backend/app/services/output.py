import av
from fractions import Fraction
from time import perf_counter
from .video import frames
from ..vision.detection import Detector, draw


class Writer:
    def __init__(self, path):
        self.out = av.open(str(path), "w")
        self.s = None
        self.last = -1

    def add(self, t, image):
        h, w = image.shape[:2]
        if self.s is None:
            self.s = self.out.add_stream("libx264", rate=30)
            self.s.codec_context.thread_count = 2
            self.s.width, self.s.height = w - w % 2, h - h % 2
            self.s.pix_fmt = "yuv420p"
            self.s.codec_context.time_base = Fraction(1, 90000)
            self.s.options = {"preset": "veryfast"}
        f = av.VideoFrame.from_ndarray(image, format="bgr24")
        f.time_base = Fraction(1, 90000)
        self.last = f.pts = max(self.last + 1, round(t * 90000))
        for p in self.s.encode(f):
            self.out.mux(p)

    def close(self):
        if self.s:
            for p in self.s.encode():
                self.out.mux(p)
        self.out.close()


def annotate(src, dst, detector: Detector):
    writer = Writer(dst)
    start = perf_counter()
    count = 0
    try:
        for i, (t, image) in enumerate(frames(src), 1):
            boxes = detector.detect(image)
            count += len(boxes)
            writer.add(t, draw(image, boxes))
    finally:
        writer.close()
    return dict(frames=i, boxes=count, fps=i / (perf_counter() - start))


def convert_mpeg(src, dst):
    """Convert the video stream locally so the browser can play legacy CCTV."""
    writer = Writer(dst)
    try:
        for t, image in frames(src):
            writer.add(t, image)
    finally:
        writer.close()
