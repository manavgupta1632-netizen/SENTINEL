from backend.app.services.evaluation import event_metrics, box_metrics
from scripts.evaluate import split
import pytest


def test_metrics():
    a = dict(scene="A", zone="West", kind="entry", time=5)
    r = event_metrics([a], [dict(a, time=5.1), dict(a, time=5.3)], 1800)
    assert (
        r["duplicates"] == 1
        and r["false_alarms_per_hour"] == 2
        and r["mae_seconds"] == pytest.approx(0.1)
    )
    assert event_metrics([], [], 0)["f1"] is None

    def box(i, k):
        return ("A", i, "person", [1, 2, 3, 4], k, 0.95)

    r = box_metrics([box(0, 1), box(1, 1)], [box(0, 2), box(1, 3)])
    assert r["map50_95"] == 1 and r["id_switches"] == 1
    assert box_metrics([box(0, 1)], [])["recall"] == 0
    with pytest.raises(ValueError):
        split([dict(scene="a", split="test"), dict(scene="a", split="train")])
