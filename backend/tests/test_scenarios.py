from fastapi.testclient import TestClient
from backend.app.api.main import create
import pytest
from time import sleep


@pytest.mark.parametrize(
    "scene,expected",
    [
        ("movement", ["entry", "repeated turns", "exit", "entry", "repeat visit"]),
        ("border", ["crossing"]),
        ("dwell", ["entry", "presence", "stationary", "exit"]),
        ("fence", ["fence entry", "fence exit"]),
    ],
)
def test_scenario(tmp_path, scene, expected, monkeypatch):
    monkeypatch.setattr("backend.app.services.analysis.DEMO_DELAY", 0)
    with TestClient(create(tmp_path)) as c:
        video = c.post("/api/demo", params={"scenario": scene}).json()
        path = "/api/videos/" + video["id"]
        assert len(c.get(path + "/zones").json()) == 1
        session = c.post(path + "/sessions").json()
        sid = session["id"]
        for _ in range(300):
            state = c.get("/api/sessions/" + sid).json()
            if state["status"] != "running":
                break
            sleep(0.05)
        assert state["status"] == "completed", state
        events = c.get("/api/events?session=" + sid).json()[::-1]
        print(scene, [(e["kind"], round(e["time"], 1)) for e in events])
        assert [e["kind"] for e in events] == expected
        for e in events:
            if e["kind"] == "presence":
                assert "sampled timestamps" in e["explanation"]
            assert e["explanation"] and e["status"] == "pending"
            assert c.get(f"/api/events/{e['id']}/evidence").content.startswith(
                b"\xff\xd8"
            )
