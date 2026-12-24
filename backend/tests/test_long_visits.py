import pytest
import json
from fastapi.testclient import TestClient
from backend.app.api.main import create
from scripts.mot_long13 import visits, assess, pair_boxes, replay
from backend.app.vision.detection import Box


def test_gaps_entries_and_reentry():
    inside = {7: (380, 100, 460, 380)}
    outside = {7: (20, 100, 80, 380)}
    assert visits([inside] * 60) == []
    assert visits([inside] * 60 + [{}] + [inside] * 60) == []
    assert visits([inside] * 62 + [outside] + [inside] * 61) == [(7, 60), (7, 123)]


def test_simultaneous_and_missing():
    pairs = {i: {1: 8, 2: 9} for i in range(0, 61, 6)}
    report = assess([(1, 60), (2, 60)], [(8, 60), (8, 66)], pairs)
    assert report["metrics"]["tp"] == 1 and report["metrics"]["fp"] == 1
    assert report["visits"][1]["matched"] is False
    assert assess([], [(1, 0)], {})["metrics"]["fp"] == 1
    assert assess([(1, 60)], [], {})["metrics"]["fn"] == 1


def test_support_and_time_limits():
    pairs = {i: {1: 8} if i < 30 else {} for i in range(0, 61, 6)}
    assert not assess([(1, 60)], [(8, 60)], pairs)["metrics"]["tp"]
    pairs[30] = {1: 8}
    assert assess([(1, 60)], [(8, 75)], pairs)["metrics"]["tp"] == 1
    assert not assess([(1, 60)], [(8, 76)], pairs)["metrics"]["tp"]


def test_no_double_credit():
    a = (20, 20, 60, 80)
    assert len(pair_boxes({1: a, 2: a}, [Box(a, 0.8, 4)])) == 1
    assert pair_boxes({1: a}, [Box((80, 80, 100, 100), 0.8, 4)]) == {}


def test_time_alone_can_credit_a_different_visit():
    labels = [{1: (310, 100, 350, 200)}] * 90
    detections = [[((500, 100, 540, 200), 0.9)]] * 15
    result = replay(labels, detections)
    assert result["time_only"]["tp"] == 1
    assert result["metrics"]["tp"] == 0
    assert result["metrics"]["fp"] == result["metrics"]["fn"] == 1
    with pytest.raises(ValueError, match="cover"):
        replay(labels, detections[:-1])


def test_aggregate_visit_report(tmp_path):
    with TestClient(create(tmp_path)) as client:
        route = "/api/benchmarks/visits"
        assert client.get(route).json() == []
        p = tmp_path / "reports/v13/mot17/long-visits.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        data = dict(
            summary=dict(
                independent_event_labels=False,
                sample_hz=5,
                initial=dict(reference=2, matched=1),
                later=dict(reference=1, matched=0),
                metrics=dict(tp=1, fp=1, fn=2),
            ),
            scenes={
                s: dict(time_only=dict(tp=1), visits=["private"]) for s in ("02", "04")
            },
        )
        p.write_text(json.dumps(data))
        rows = client.get(route).json()
        assert len(rows) == 1 and rows[0]["timed"] == 2 and rows[0]["tp"] == 1
        assert rows[0]["initial"] == [1, 2] and rows[0]["f1"] == 0.4
        assert "private" not in str(rows)
        data["summary"]["metrics"]["tp"] = 2
        p.write_text(json.dumps(data))
        assert client.get(route).status_code == 422


def test_chunk_resume_avoids_repeated_inference(tmp_path, monkeypatch):
    from scripts import mot_long13 as m
    from types import SimpleNamespace

    monkeypatch.setattr(m, "OUT", tmp_path)
    monkeypatch.setattr(m, "LENGTH", {"02": 12})
    monkeypatch.setattr(
        m,
        "frames",
        lambda _: ((i / 30, SimpleNamespace(shape=(540, 960, 3))) for i in range(12)),
    )
    calls = []

    def analyze(image, tracking):
        calls.append(tracking)
        return [], []

    detector = SimpleNamespace(analyze=analyze)
    assert m.complete("02", detector, [[], []]) == [[]] * 12
    assert m.complete("02", detector, [[], []]) == [[]] * 12
    assert len(calls) == 10
    with pytest.raises(ValueError, match="Sample mismatch"):
        m.complete("02", detector, [[1], []])
