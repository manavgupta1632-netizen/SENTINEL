from fastapi.testclient import TestClient
from backend.app.api.main import create
from backend.app.database.store import Store
import pytest


def test_missing_recording_can_be_removed_without_starting(tmp_path):
    with TestClient(create(tmp_path), raise_server_exceptions=False) as client:
        v = client.post("/api/demo").json()["id"]
        url = "/api/videos/" + v
        (tmp_path / "uploads" / (v + ".mp4")).unlink()
        assert client.get(url + "/media").status_code == 404
        assert client.post(url + "/sessions").status_code == 409
        assert not client.get("/api/sessions").json()
        assert client.delete(url).is_success


def test_missing_mpeg_original_does_not_silently_use_preview(tmp_path):
    db = Store(tmp_path)
    db.add_video("a" * 32, "original.MPEG", 0, [])
    db.engine.dispose()
    (tmp_path / "uploads" / ("a" * 32 + ".mp4")).write_bytes(b"preview")
    with TestClient(create(tmp_path)) as client:
        url = "/api/videos/" + "a" * 32
        assert client.get(url + "/media").content == b"preview"
        assert "Original recording" in client.post(url + "/sessions").json()["detail"]
        assert not client.get("/api/sessions").json()


def test_corrupt_after_upload_leaves_no_output(tmp_path):
    from time import sleep

    with TestClient(create(tmp_path)) as client:
        v = client.post("/api/demo").json()["id"]
        (tmp_path / "uploads" / (v + ".mp4")).write_bytes(b"corrupted")
        sid = client.post(f"/api/videos/{v}/sessions").json()["id"]
        for _ in range(100):
            state = client.get("/api/sessions/" + sid).json()
            if state["status"] != "running":
                break
            sleep(0.05)
        assert state["status"] == "failed"
        assert "decode" in state["error"].lower()
        assert str(tmp_path) not in state["error"]
        assert not list((tmp_path / "evidence").iterdir())
        assert client.get("/api/health").json()["active"] is None


@pytest.mark.parametrize("status", ["running", "paused", "stopping"])
def test_retention_skips_active_and_cleans_after_recovery(tmp_path, status):
    db = Store(tmp_path)
    db.add_video("old", "old", 1, [])
    db.add_video("new", "new", 1, [])
    db.start("run", "old", "mock", db.config(), [])
    db.write("update videos set created=0 where id='old'")
    db.write("update sessions set status=:value", value=status)
    files = [
        tmp_path / "uploads" / "old.mp4",
        tmp_path / "uploads" / "old.mpg",
        tmp_path / "evidence" / "run.mp4",
    ]
    for f in files:
        f.write_bytes(b"fixture")
    new = tmp_path / "uploads" / "new.mp4"
    new.write_bytes(b"keep")
    db.purge(1)
    assert all(f.exists() for f in files)
    db.engine.dispose()
    db = Store(tmp_path)
    assert db.rows("select status from sessions")[0]["status"] == "interrupted"
    db.purge(1)
    assert all(not f.exists() for f in files)
    assert new.read_bytes() == b"keep"
    assert db.rows("select id from videos") == [dict(id="new")]
    assert not db.rows("select id from sessions")
    db.engine.dispose()
