import sqlite3
import pytest
from fastapi.testclient import TestClient
from backend.app.api.main import create
from backend.app.database.store import Store, MIGRATIONS
from backend.app.services.incidents import IncidentIndex
from backend.app.rules.engine import Observation, Spatial
from backend.app.vision.tracking import ByteTracker, Box
from backend.app.schemas.zone import Zone


def test_migrate_review_and_purge(tmp_path):
    with sqlite3.connect(tmp_path / "sentinel.db") as old:
        old.executescript(
            MIGRATIONS[0]
            + """;
        pragma user_version=1;
        insert into videos values('v','legacy',1,0);
        insert into sessions(id,video,status) values('s','v','completed');
        insert into events(id,session,status) values(8,'s','confirmed');
        insert into evidence values(8,X'1234',NULL);
        insert into reviews values(1,8,'confirmed',0);
        """
        )
    old.close()
    db = Store(tmp_path)
    assert db.incidents()[0]["status"] == "confirmed"
    assert db.rows("select * from reviews")[0]["event"] == 8
    assert db.rows("select jpeg from evidence")[0]["jpeg"] == bytes.fromhex("1234")
    db.remove("v")
    assert not db.incidents() and not db.rows("select * from incidents")
    db.engine.dispose()


def test_group_and_review(tmp_path):
    db = Store(tmp_path)
    db.add_video("v", "test", 1, [])
    db.start("s", "v", "test", db.config(), [])
    index = IncidentIndex()

    def add(t, kind, person=1):
        obs = Observation(person, "Fence", kind, t, "test")
        i = db.observe("s", obs, b"jpeg", previous=index.previous(obs))
        index.record(obs, i)
        return i

    head = add(0, "fence entry")
    db.review_incident(head, head, "confirmed")
    add(0.3, "fence exit")
    add(0.45, "fence entry", 2)
    tail = add(0.6, "fence entry")
    assert len(db.incidents(status="pending")) == 2
    add(1, "fence exit", 2)
    add(2, "fence entry", 2)
    assert len(db.incidents()) == 3
    db.engine.dispose()
    with TestClient(create(tmp_path)) as c:
        assert c.get("/api/analytics?demo=true").json()["reviews"] == [
            {"status": "pending", "count": 3}
        ]
        uri = f"/api/incidents/{head}"
        assert (
            c.put(uri, json=dict(last_event=head, status="confirmed")).status_code
            == 409
        )
        assert c.put(uri, json=dict(last_event=tail, status="dismissed")).is_success
        assert len(c.get("/api/incidents?status=pending").json()) == 2
        timeline = c.get("/api/incidents?status=dismissed").json()[0]["timeline"]
        assert [e["time"] for e in timeline] == [0, 0.3, 0.6]
        assert all(
            c.get(f"/api/events/{e['id']}/evidence").content == b"jpeg"
            for e in timeline
        )
    db = Store(tmp_path)
    assert len(db.incidents(status="dismissed")) == 1
    assert len(db.rows("select * from reviews")) == 4
    db.engine.dispose()


@pytest.mark.parametrize("fps", [15, 25, 60])
def test_clock(fps):
    tracker = ByteTracker()
    box = Box((5, 5, 45, 95), 0.9)

    def at(i, visible=True):
        return tracker.update([box] if visible else [], 100, 100, timestamp=i / fps)

    at(0)
    original = at(1)[0].id
    for i in range(2, int(0.4 * fps)):
        at(i, False)
    assert at(int(0.4 * fps))[0].id == original
    for i in range(int(0.4 * fps) + 1, 2 * fps):
        at(i, False)
    at(2 * fps)
    assert original != at(2 * fps + 1)[0].id


def test_edge_jitter_dwell_and_exit():
    z = Zone(
        name="A",
        kind="zone",
        dwell=1,
        points=[(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)],
    )
    engine = Spatial([z])

    def update(t, x):
        return [e.kind for e in engine.update(1, t, (x, 0.5))]

    assert not update(0, 0.4)
    assert not update(0.7, 0.19)
    assert not update(0.76, 0.4)
    assert update(1, 0.4) == ["presence"]
    assert not update(1.1, 0.19)
    assert update(1.25, 0.19) == ["exit"]
    assert update(1.4, 0.5) == ["entry"]
    assert not update(2.6, 0.5)
