import pytest
from scripts.evaluate import split
from backend.app.services.evaluation import audit_events


def test_disjoint(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.write_bytes(b"a")
    b.write_bytes(b"b")
    first = dict(
        scene="one", path=str(a), split="test", group="lab", events=[], duration=3
    )
    second = dict(scene="two", path=str(b), split="train", group="lab")
    assert split([first]) == [first]
    with pytest.raises(ValueError, match="groups"):
        split([first, second])
    with pytest.raises(ValueError, match="Duplicate recording"):
        split([first, dict(second, group="other", path=str(a))])
    with pytest.raises(ValueError, match="event label"):
        split([dict(first, events=[dict(zone="Unknown", time=0, kind="entry")])])


def test_audit():
    e = dict(zone="A", kind="entry", scene="s", time=1)
    r = audit_events(
        [e, dict(e, time=3)], [dict(e, time=1.2), e, dict(e, scene="other")]
    )
    assert [c["status"] for c in r["cases"]] == [
        "matched",
        "missed",
        "duplicate",
        "extra",
    ]
    assert r["metrics"]["fp"] == 2 and r["cases"][0]["actual"] == 1
    assert audit_events([], [])["metrics"]["precision"] is None
    assert audit_events([], [e])["cases"][0]["status"] == "extra"
    assert audit_events([e], [])["cases"][0]["actual"] is None
    with pytest.raises(ValueError):
        audit_events([], [], tolerance=-1)


def test_variable_clock_and_truncated_media(tmp_path):
    from backend.app.services.video import frames, duration_hint
    from backend.app.services.output import Writer
    import numpy as np
    from backend.app.api.main import create
    from fastapi.testclient import TestClient

    clip = tmp_path / "variable.mp4"
    w = Writer(clip)
    times = [0, 0.04, 0.14, 0.22, 0.55, 0.6]
    for t in times:
        w.add(t, np.zeros((64, 96, 3), dtype=np.uint8))
    w.close()
    assert [t for t, _ in frames(clip)] == pytest.approx(times, abs=0.001)
    assert duration_hint(clip) is None  # stream duration is shorter than the final PTS
    with TestClient(create(tmp_path)) as c:
        assert c.get("/api/storage").json()["uploads"] == 0
        assert (
            c.post(
                "/api/videos", files={"file": ("bad.mp4", clip.read_bytes()[:50])}
            ).status_code
            == 422
        )
        assert c.get("/api/storage").json()["uploads"] == 0
        assert c.get("/api/events/404/evidence").status_code == 404
        cfg = c.get("/api/config").json()
        assert c.put("/api/config", json=dict(cfg, confidence=2)).status_code == 422
        assert c.get("/api/config").json() == cfg


def test_report_download(tmp_path):
    import csv
    import json
    import io
    from backend.app.api.main import create
    from fastapi.testclient import TestClient

    with TestClient(create(tmp_path)) as c:
        assert c.get("/api/comparison").json() is None
        assert c.get("/api/comparison/runs.csv").status_code == 404
        p = tmp_path / "reports/v12/comparison.json"
        p.parent.mkdir(parents=True)
        p.write_text("bad")
        assert c.get("/api/comparison").status_code == 422
        p.write_text(
            json.dumps(
                dict(
                    versions=[{}],
                    runs=[{}],
                    kinds=[],
                    cases=[dict(scene="=A1", zone="a,b", status="missed", expected=0)],
                )
            )
        )
        rows = list(
            csv.DictReader(io.StringIO(c.get("/api/comparison/cases.csv").text))
        )
        assert (
            rows[0]["scene"] == "'=A1"
            and rows[0]["zone"] == "a,b"
            and rows[0]["expected"] == "0"
        )
        assert c.get("/api/comparison/other.csv").status_code == 422


def test_ten_minute_generated_run(tmp_path, monkeypatch):
    """Fast pipeline soak, no neural model and no simulated wait."""
    import numpy as np
    from time import sleep
    from fastapi.testclient import TestClient
    from backend.app.api.main import create
    from backend.app.services.output import Writer
    from backend.app.services.video import frames

    monkeypatch.setattr("backend.app.services.analysis.DEMO_DELAY", 0)

    def generate(path, scenario):
        w = Writer(path)
        image = np.zeros((90, 160, 3), dtype=np.uint8)
        image[30:60, 70:86] = (65, 225, 140)
        for i in range(1201):
            w.add(i / 2, image)
        w.close()

    monkeypatch.setattr("backend.app.api.main.demo", generate)
    with TestClient(create(tmp_path)) as c:
        v = c.post("/api/demo").json()["id"]
        sid = c.post(f"/api/videos/{v}/sessions").json()["id"]
        for _ in range(600):
            state = c.get("/api/sessions/" + sid).json()
            if state["status"] != "running":
                break
            sleep(0.1)
        assert state["status"] == "completed", state
        assert state["seconds"] == 600 and state["frames"] == 1201
        assert state["active_seconds"] > 0 and state["cpu_percent"] >= 0
        assert state["output_bytes"] == c.get("/api/storage").json()["outputs"] > 0
        assert sum(1 for _ in frames(tmp_path / "evidence" / (sid + ".mp4"))) == 1201
        assert c.delete("/api/videos/" + v).is_success
        assert c.get("/api/storage").json()["outputs"] == 0


def test_interrupted_restart_and_missing_clip(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from backend.app.api.main import create
    from backend.app.database.store import Store
    from backend.app.services.video import demo
    import time
    import json
    import hashlib

    db = Store(tmp_path)
    video = "a" * 32
    db.add_video(video, "demo", 1, [])
    demo(tmp_path / "uploads" / (video + ".mp4"))
    db.start("b" * 32, video, "synthetic", db.config(), [])
    db.engine.dispose()
    monkeypatch.setattr("backend.app.services.analysis.DEMO_DELAY", 0)
    target = tmp_path / "reports/v12/comparison.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            dict(
                versions=[{}],
                runs=[dict(scene="A", hash=hashlib.sha256(b"abc").hexdigest())],
                kinds=[],
                cases=[],
            )
        )
    )
    with TestClient(create(tmp_path)) as c:
        assert c.get("/api/sessions").json()[0]["status"] == "interrupted"
        assert c.get("/api/comparison/clip/0").status_code == 404
        p = tmp_path / "datasets/cctv/extra/A-test.mp4"
        p.parent.mkdir(parents=True)
        p.write_bytes(b"changed")
        assert c.get("/api/comparison/clip/0").status_code == 409
        sid = c.post("/api/videos/" + video + "/sessions").json()["id"]
        for _ in range(300):
            state = c.get("/api/sessions/" + sid).json()
            if state["status"] != "running":
                break
            time.sleep(0.05)
        assert state["status"] == "completed"
        assert len(c.get("/api/sessions").json()) == 2
