import pytest
from experiments.objects import Unavailable, confusion, Candidate


def test_objects():
    stub = Unavailable()
    assert not stub.manifest.enabled and not stub.manifest.classes
    with pytest.raises(RuntimeError):
        stub.assess(None)
    fake = Candidate(label="mock", score=0.6, box=(0, 0, 1, 1))
    assert fake.status == "pending"
    assert confusion({"phone": [fake], "umbrella": [], "bottle": []}) == {
        "phone": 1,
        "umbrella": 0,
        "bottle": 0,
    }


def test_candidate_review(tmp_path):
    from backend.app.vision.objects import KnifeReview
    from backend.app.vision.detection import Box
    import numpy as np

    image = np.zeros((100, 100, 3), np.uint8)
    rule = KnifeReview()
    assert not rule.update(0, [], image)
    boxes = [Box((0, 10, 60, 60), 0.8)]
    assert rule.update(1, boxes, image)[0].track is None
    assert not rule.update(1.2, boxes, image)
    assert rule.update(4, boxes, image)


def test_knife_sample(tmp_path):
    from backend.app.api.main import create
    from fastapi.testclient import TestClient
    from time import sleep
    from backend.app.core.settings import ROOT, defaults
    from backend.app.vision.detection import YoloX
    import cv2

    with TestClient(create(tmp_path)) as c:
        health = c.get("/api/health").json()
        if not (health["objects"] and health["sample"]):
            assert c.post("/api/demo?scenario=knife").status_code == 409
            pytest.skip("Optional sample or verified weights missing")
        v = c.post("/api/demo?scenario=knife").json()
        assert v["demo"] == 2
        s = c.post("/api/videos/" + v["id"] + "/sessions").json()
        for _ in range(150):
            state = c.get("/api/sessions/" + s["id"]).json()
            if state["status"] != "running":
                break
            sleep(0.1)
        assert state["status"] == "completed", state
        events = c.get("/api/events").json()
        print(events)
        assert len(events) == 1
        e = events[0]
        assert (
            e["track"] is None
            and e["status"] == "pending"
            and e["kind"] == "knife candidate"
        )
        assert c.get("/api/analytics?demo=true").json()["kinds"][0]["count"] == 1
        assert not c.get("/api/analytics").json()["kinds"]
        url = "/api/events/" + str(e["id"])
        assert c.get(url + "/evidence").is_success
        assert c.put(url, json={"status": "dismissed"}).is_success
        assert c.get("/api/events").json()[0]["status"] == "dismissed"
        d = YoloX(defaults())
        sample = ROOT / "datasets/basketball1.png"
        if sample.exists():
            people, objects = d.analyze(cv2.imread(str(sample)), True)
            assert people and not objects
        assert not d.analyze(cv2.imread(str(ROOT / "datasets/santoku.jpg")))[1]


def test_recording_opt_in(tmp_path):
    from fastapi.testclient import TestClient
    from backend.app.api.main import create
    from time import sleep
    import json

    with TestClient(create(tmp_path)) as c:
        h = c.get("/api/health").json()
        if not h["objects"] or not h["sample"]:
            pytest.skip("Optional assets")
        sample = c.post("/api/demo?scenario=knife").json()
        data = c.get("/api/videos/" + sample["id"] + "/media").content
        video = c.post("/api/videos", files={"file": ("controlled.mp4", data)}).json()
        url = "/api/videos/" + video["id"] + "/sessions"
        for enabled in (False, True):
            sid = c.post(url, params={"knife_review": enabled}).json()["id"]
            for _ in range(300):
                state = c.get("/api/sessions/" + sid).json()
                if state["status"] != "running":
                    break
                sleep(0.15)
            assert state["status"] == "completed"
            assert json.loads(state["config"])["knife_review"] == enabled
            assert len(c.get("/api/events?session=" + sid).json()) == int(enabled)
        cfg = c.get("/api/config").json()
        c.put("/api/config", json=dict(cfg, model="weights/not-present.onnx"))
        assert not c.get("/api/health").json()["objects"]
        assert c.post(url + "?knife_review=true").status_code == 409
        assert c.post("/api/demo?scenario=knife").status_code == 409
