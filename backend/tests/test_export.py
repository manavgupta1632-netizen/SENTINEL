from scripts.export import export
import json
from backend.app.database.store import Store


def test_export(tmp_path):
    db = Store(tmp_path)
    db.write("insert into videos values('a','private.mp4',0,0)")
    db.start("s", "a", "m", db.config(), [])
    data = export(tmp_path).read_text()
    assert "private" not in data and json.loads(data)["runs"][0]["status"] == "running"
    assert db.rows("select status from sessions")[0]["status"] == "running"
