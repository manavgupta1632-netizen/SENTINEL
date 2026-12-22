from backend.app.database.store import Store
from backend.app.rules.engine import Observation
from backend.app.services.evidence import Evidence, masked, jpeg
import numpy as np


def test_persist(tmp_path):
    db = Store(tmp_path)
    db.write("insert into videos values('a','test',1,0)")
    db.start("s", "a", "mock", db.config(), [])
    frame = masked(np.zeros((360, 640, 3), np.uint8))
    ev = Evidence(True)
    ev.push(0, frame)
    i = db.observe("s", Observation(3, "A", "entry", 0, "test"), jpeg(frame), ev.clip())
    db.review(i, "dismissed")
    db.engine.dispose()
    db = Store(tmp_path)
    assert db.events("s", "dismissed")[0]["has_clip"]
    assert not db.events(status="pending")
    assert db.rows("select jpeg from evidence")[0]["jpeg"] == jpeg(frame)
    assert db.rows("select status from sessions")[0]["status"] == "interrupted"
    db.purge(1)
    for table in ["videos", "reviews", "evidence", "events"]:
        assert not db.rows("select * from " + table)
