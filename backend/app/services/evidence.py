import cv2
import av
import io
from collections import deque


def masked(image):
    return cv2.resize(
        cv2.resize(image, (24, 14), interpolation=cv2.INTER_AREA),
        image.shape[1::-1],
        interpolation=cv2.INTER_NEAREST,
    )


def jpeg(image):
    ok, data = cv2.imencode(".jpg", image)
    if not ok:
        raise ValueError("Snapshot encoding failed")
    return data.tobytes()


class Evidence:
    def __init__(self, clips):
        self.history = deque(maxlen=16)
        self.enabled = clips

    def push(self, t, image):
        if self.enabled and (not self.history or t - self.history[-1][0] >= 0.18):
            self.history.append((t, cv2.resize(image, (480, 270))))

    def clip(self):
        if not self.history:
            return None
        target = io.BytesIO()
        with av.open(target, "w", format="mp4") as out:
            s = out.add_stream("libx264", rate=5)
            s.codec_context.thread_count = 1
            s.width, s.height, s.pix_fmt = 480, 270, "yuv420p"
            for _, image in self.history:
                for packet in s.encode(
                    av.VideoFrame.from_ndarray(image, format="bgr24")
                ):
                    out.mux(packet)
            for packet in s.encode():
                out.mux(packet)
        return target.getvalue()
