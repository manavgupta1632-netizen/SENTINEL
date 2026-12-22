"""Small, deterministic test scenes. All coordinates are normalized."""

from ..schemas.zone import Zone


def area(name, left, right, dwell=20, kind="zone"):
    return Zone(
        name=name,
        kind=kind,
        dwell=dwell,
        points=[(left, 0.28), (right, 0.28), (right, 0.87), (left, 0.87)],
    )


# Time in tenths of a second and horizontal coordinate of the mock box.
SCENES = {
    "grid": ("Grid walk", [], [(0, 0.1), (99, 0.9)]),
    "movement": (
        "Restricted movement",
        [area("Restricted area", 0.23, 0.88)],
        [(0, 0.1), (37, 0.78), (63, 0.32), (89, 0.78), (127, 0.1), (151, 0.54)],
    ),
    "border": (
        "Boundary crossing",
        [Zone(name="Boundary", kind="line", points=[(0.5, 0.18), (0.5, 0.9)])],
        [(0, 0.1), (58, 0.9)],
    ),
    "dwell": (
        "Prolonged presence",
        [area("No entry", 0.3, 0.7, 2)],
        [(0, 0.1), (25, 0.48), (65, 0.48), (90, 0.9)],
    ),
    "fence": (
        "Simulated fence",
        [area("Fence strip", 0.41, 0.59, 20, "fence")],
        [(0, 0.1), (60, 0.9)],
    ),
}


def kitchen_sample(path, sample):
    """Repeat a licensed still for local review. No mocked detection."""
    import cv2
    import av

    image = cv2.imread(str(sample))
    with av.open(str(path), "w") as out:
        stream = out.add_stream("libx264", rate=4)
        stream.width, stream.height = image.shape[1], image.shape[0]
        stream.pix_fmt = "yuv420p"
        for _ in range(12):
            for packet in stream.encode(
                av.VideoFrame.from_ndarray(image, format="bgr24")
            ):
                out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
