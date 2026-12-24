from fastapi.testclient import TestClient
from backend.app.api.main import create
from time import sleep


def test_flow(tmp_path):
    with TestClient(create(tmp_path)) as c:
        assert c.get("/docs").is_success and c.get("/openapi.json").is_success
        assert (
            c.post("/api/demo", headers={"origin": "https://invalid.org"}).status_code
            == 403
        )
        for name in ("a.mp4", "b.txt"):
            assert c.post(
                "/api/videos", files={"file": (name, b"broken")}
            ).status_code in [415, 422]
        v = c.post("/api/demo").json()["id"]
        url = "/api/videos/" + v
        raw = c.get(url + "/media").content
        assert c.post(
            "/api/videos", files={"file": ("../../input.mp4", raw)}
        ).is_success
        z = url + "/zones"
        body = dict(
            name="Test",
            kind="zone",
            points=[[0.15, 0.1], [0.75, 0.1], [0.75, 0.9], [0.15, 0.9]],
            dwell=0.2,
        )
        i = c.post(z, json=body).json()[0]["id"]
        assert (
            c.put(z + "/" + str(i), json=dict(body, name="Changed")).json()[0]["name"]
            == "Changed"
        )
        s = c.post(url + "/sessions").json()["id"]
        path = "/api/sessions/" + s
        assert c.post(path + "/pause").json()["status"] == "paused"
        assert c.get("/api/health").json()["active"] == s
        assert c.delete(url).status_code == 409
        c.post(path + "/resume")
        for _ in range(100):
            events = c.get("/api/events").json()
            if len(events) >= 2:
                break
            sleep(0.1)
        assert events, c.get(path).json()
        assert c.get(path + "/preview").is_success
        assert c.get(path).json()["cpu_percent"] >= 0
        c.post(path + "/stop")
        for _ in range(100):
            if c.get(path).json()["status"] == "stopped":
                break
            sleep(0.05)
        assert c.get(path + "/output").is_success
        from backend.app.services.video import frames

        state = c.get(path).json()
        times = [t for t, _ in frames(tmp_path / "uploads" / (v + ".mp4"))]
        assert state["seconds"] == times[state["frames"] - 1]
        e = "/api/events/" + str(events[0]["id"])
        assert c.get(e + "/evidence").content.startswith(b"\xff\xd8")
        assert c.put(e, json=dict(status="confirmed")).is_success
        assert c.get("/api/events?status=confirmed").json()
        assert c.get("/api/analytics?demo=true").json()["kinds"]
        assert c.delete(z + "/" + str(i)).json() == []
        assert c.delete(url).is_success
        assert not c.get("/api/events").json()


def test_real_pipeline(tmp_path):
    import cv2
    import pytest
    from backend.app.core.settings import ROOT, defaults
    from backend.app.services.output import Writer, frames

    sample = ROOT / "datasets/basketball1.png"
    if not sample.exists() or not (ROOT / defaults().model).exists():
        pytest.skip("Optional OpenCV smoke assets")
    src = tmp_path / "sample.mp4"
    out = Writer(src)
    for i in range(8):
        out.add(i / 10, cv2.imread(str(sample)))
    out.close()
    with TestClient(create(tmp_path)) as c:
        cfg = c.get("/api/config").json()
        assert cfg["zone_resize_guard"] is False
        assert c.put(
            "/api/config", json=dict(cfg, clips=True, mask=True, zone_resize_guard=True)
        ).is_success
        assert c.get("/api/config").json()["zone_resize_guard"] is True
        v = c.post(
            "/api/videos", files={"file": ("test.mp4", src.read_bytes())}
        ).json()["id"]
        url = "/api/videos/" + v
        c.post(
            url + "/zones",
            json=dict(
                name="Court",
                kind="zone",
                points=[[0, 0], [1, 0], [1, 1], [0, 1]],
                dwell=0.2,
            ),
        )
        s = c.post(url + "/sessions").json()["id"]
        for _ in range(200):
            state = c.get("/api/sessions/" + s).json()
            if state["status"] != "running":
                break
            sleep(0.1)
        assert state["status"] == "completed" and state["frames"] == 8
        events = c.get("/api/events").json()
        assert events and not events[0]["demo"]
        clip = tmp_path / "clip.mp4"
        clip.write_bytes(
            c.get("/api/events/" + str(events[0]["id"]) + "/evidence?clip=true").content
        )
        assert len(list(frames(clip))) >= 1


def test_mpeg_upload(tmp_path):
    import av
    import numpy as np
    from backend.app.services.video import frames

    path = tmp_path / "test.mpg"
    with av.open(str(path), "w", format="mpeg") as out:
        stream = out.add_stream("mpeg1video", rate=25)
        stream.width, stream.height = 160, 120
        for i in range(25):
            frame = av.VideoFrame.from_ndarray(
                np.full((120, 160, 3), i * 8, np.uint8), format="bgr24"
            )
            for packet in stream.encode(frame):
                out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
    source = [t for t, _ in frames(path)]
    with TestClient(create(tmp_path)) as c:
        assert (
            c.post("/api/videos", files={"file": ("bad.mpg", b"bad")}).status_code
            == 422
        )
        r = c.post("/api/videos", files={"file": ("play.mpg", path.read_bytes())})
        assert r.is_success, r.text
        output = tmp_path / "preview.mp4"
        output.write_bytes(c.get("/api/videos/" + r.json()["id"] + "/media").content)
        assert np.allclose(source, [t for t, _ in frames(output)], atol=0.001)
        with av.open(str(output)) as container:
            assert container.streams.video[0].name == "h264"
        original = tmp_path / "uploads" / (r.json()["id"] + ".mpg")
        assert original.read_bytes() == path.read_bytes()
        c.delete("/api/videos/" + r.json()["id"]).raise_for_status()
        assert not list((tmp_path / "uploads").iterdir())
