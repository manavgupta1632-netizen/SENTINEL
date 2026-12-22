"""Export aggregate counts and timings without source names or media."""

from backend.app.core.settings import ROOT
from backend.app.database.store import Store
from backend.app.services.analytics import analytics
import json


def export(root):
    db = Store(root, recover=False)
    report = {key: analytics(db, i) for i, key in enumerate(("recordings", "demos"))}
    report["runs"] = db.rows(
        "select demo,model,status,frames,seconds,fps,latency,ram from sessions join videos on sessions.video=videos.id"
    )
    report["evaluations"] = [
        json.loads(r["report"]) for r in db.rows("select report from evaluations")
    ]
    path = root / "reports" / "summary.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2))
    db.engine.dispose()
    return path


if __name__ == "__main__":
    print(export(ROOT))
