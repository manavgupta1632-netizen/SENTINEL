from contextlib import contextmanager
from pathlib import Path
import av
import cv2
import numpy as np


@contextmanager
def container_for(path):
    try:
        with av.open(
            str(path),
            options={
                "protocol_whitelist": "file",
                "format_whitelist": "mov,mp4,m4a,3gp,3g2,mj2,avi,matroska,webm,mpeg,mpegvideo",
                "threads": "2",
            },
        ) as container:
            yield container
    except av.FFmpegError:
        raise ValueError(
            "Cannot decode recording. Check the file and re-upload a readable copy."
        ) from None


def duration_hint(path):
    """Best-effort video duration. Never use the estimate for event timing."""
    with container_for(path) as container:
        if not container.streams.video:
            return None
        stream = container.streams.video[0]
        if (
            stream.average_rate
            and stream.base_rate
            and abs(float(stream.average_rate / stream.base_rate) - 1) > 0.05
        ):
            return None
        if stream.duration and stream.duration > 0 and stream.time_base:
            return float(stream.duration * stream.time_base)
        return None


def frames(path: Path):
    """Yield presentation seconds and BGR pixels. Only local containers."""
    with container_for(path) as container:
        if (
            not set(container.format.name.split(","))
            & {"mov", "mp4", "avi", "webm", "matroska", "mpeg", "mpegvideo"}
            or not container.streams.video
        ):
            raise ValueError("Expected MP4, AVI, MOV, MPEG or WebM video")
        stream = container.streams.video[0]
        if stream.width * stream.height > 9000000:
            raise ValueError("Resolution exceeds 9 MP")
        fps = float(stream.average_rate or 25)
        origin = None
        last = -1.0
        for i, f in enumerate(container.decode(stream)):
            # Missing PTS must continue from the preceding presentation time,
            # including streams whose first PTS is nonzero.
            ts = (
                float(f.time)
                if f.time is not None
                else (0.0 if origin is None else origin + last + 1 / fps)
            )
            if origin is None:
                origin = ts
            t = ts - origin
            if t < last:
                raise ValueError("Non-monotonic timestamps")
            last = t
            yield t, f.to_ndarray(format="bgr24")
        if origin is None:
            raise ValueError("Empty video")


def trajectory(n=100):
    for i in range(n):
        yield i / 10, 0.1 + 0.8 * i / (n - 1), 0.75


def demo(path: Path, scenario="grid"):
    from .scenarios import SCENES

    title, _, waypoints = SCENES[scenario]
    times, positions = zip(*waypoints)
    with av.open(str(path), "w") as out:
        s = out.add_stream("libx264", rate=10)
        s.width, s.height, s.pix_fmt = 640, 360, "yuv420p"
        for i, x in enumerate(np.interp(np.arange(times[-1] + 1), times, positions)):
            t = i / 10
            a = np.full((360, 640, 3), (42, 32, 22), np.uint8)
            for k in range(0, 640, 40):
                cv2.line(a, (k, 0), (k, 360), (60, 48, 35))
                cv2.line(a, (0, k), (640, k), (60, 48, 35))
            cv2.putText(
                a,
                "SYNTHETIC  /  " + title + "  /  " + format(t, ".1f") + " s",
                (20, 35),
                0,
                0.65,
                (212, 220, 224),
                1,
                cv2.LINE_AA,
            )
            cx = int(x * 640)
            cv2.rectangle(a, (cx - 18, 174), (cx + 18, 270), (65, 225, 140), -1)
            for packet in s.encode(av.VideoFrame.from_ndarray(a, format="bgr24")):
                out.mux(packet)
        for packet in s.encode():
            out.mux(packet)


def camera(src, path):
    from .output import Writer
    from struct import unpack

    writer = Writer(path)
    previous = -1
    try:
        for index in range(602):
            head = src.read(8)
            if not head and index:
                return
            ms, size = unpack(">II", head)
            if ms <= previous or ms > 65000 or not 1 <= size <= 2000000:
                raise ValueError("Invalid frame")
            previous = ms
            data = src.read(size)
            if not data.startswith(b"\xff\xd8"):
                raise ValueError("Invalid JPEG")
            image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if image.size > 6000000:
                raise ValueError("Frame too large")
            writer.add(ms / 1000, image)
        raise ValueError("Too many frames")
    finally:
        writer.close()
