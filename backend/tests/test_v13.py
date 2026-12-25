import json
from types import SimpleNamespace
import pytest
import numpy as np
from fastapi.testclient import TestClient
from backend.app.api.main import create
from backend.app.vision.detection import YoloX
from backend.app.core.settings import defaults
from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
from scripts.compare13 import passes, report
from scripts.audit13 import diagnose


def test_laptop_threads(tmp_path):
    cfg = defaults().model_dump()
    del cfg["inference_threads"]
    with TestClient(create(tmp_path)) as client:
        assert client.put("/api/config", json=cfg).json()["inference_threads"] == 2
        for value in (0, 5, True, 1.5):
            assert (
                client.put(
                    "/api/config", json=dict(cfg, inference_threads=value)
                ).status_code
                == 422
            )
        assert client.put("/api/config", json=dict(cfg, inference_threads=1)).is_success
        assert client.get("/api/config").json()["inference_threads"] == 1


def test_common_misses_preserve_simultaneous_counts():
    from scripts.coverage13 import coverage, classify

    e = dict(scene="same", zone="A", kind="presence", time=1)
    one = {"development": report([e, e], [e])}
    none = {"development": report([e, e], [])}
    result = coverage([one, none])
    assert result["references"] == 2 and result["by_kind"] == {"presence": 1}
    with pytest.raises(ValueError, match="Inconsistent"):
        coverage([one, {"development": report([e], [])}])
    assert [classify(i) for i in [39, 40, 80]] == ["under40", "40to79", "80plus"]


def test_independent_input_guard(tmp_path, monkeypatch):
    from scripts import final13

    monkeypatch.setattr(final13, "ROOT", tmp_path)
    folder = tmp_path / "datasets"
    folder.mkdir()
    for name in ["a", "b"]:
        (folder / name).write_text(name)
    z = dict(name="z", kind="line", points=[[0.3, 0.1], [0.3, 0.9]])
    a = dict(
        scene="a",
        group="A",
        path=str(folder / "a"),
        split="test",
        zones=[z],
        events=[dict(zone="z", kind="crossing", time=0.1)],
        duration=2,
        independent_human_labels=True,
    )
    b = dict(a, scene="b", group="B", path=str(folder / "b"), events=[])
    assert len(final13.final_inputs([a, b], set())) == 2
    assert "holdout13" in final13.DEVELOPMENT_FOLDERS
    assert "mot15" in final13.DEVELOPMENT_FOLDERS
    with monkeypatch.context() as patch:
        patch.setitem(final13.MOT15_SCENES, "copy", (0, 0, 0, 0, final13.digest(folder / "a")))
        with pytest.raises(ValueError, match="new local"):
            final13.final_inputs([a, b], set())
    with monkeypatch.context() as patch:
        patch.setitem(
            final13.VALIDATION_HASHES, "renamed.mp4", final13.digest(folder / "b")
        )
        with pytest.raises(ValueError, match="new local"):
            final13.final_inputs([a, b], set())
    with pytest.raises(ValueError, match="negative"):
        final13.final_inputs([a], set())
    with pytest.raises(ValueError, match="human"):
        final13.final_inputs([dict(a, independent_human_labels=False), b], set())
    with pytest.raises(ValueError, match="new local"):
        final13.final_inputs([a, b], {final13.digest(folder / "a")})
    for name in final13.DEVELOPMENT_FOLDERS:
        path = folder / name / "seen.mp4"
        path.parent.mkdir()
        path.write_bytes(b"seen")
        with pytest.raises(ValueError, match="new local"):
            final13.final_inputs([dict(a, path=str(path)), b], set())


def test_mot17_preview_labels():
    from scripts.mot13 import labelled

    lines = [
        "1,9,1,1,100,80,1,1,1",
        "90,7,1901,1061,80,90,1,1,0.5",
        "91,1,1,1,4,8,1,1,1",
        "2,1,1,1,4,8,0,1,1",
        "2,1,1,1,4,8,1,7,1",
    ]
    assert list(labelled("02", lines)) == [
        ("02", 0, "person", (0, 0, 50, 40), 9, 1.0),
        ("02", 89, "person", (950, 530, 960, 540), 7, 1.0),
    ]


def test_mot17_pools_counts_including_time_zero():
    from scripts.mot13 import summarize
    from backend.app.services.evaluation import scores, audit_events

    e = dict(scene="a", zone="Center", kind="entry", time=0)
    runs = {}
    for name in ("yolox", "yolo11s"):
        for scene, n in (("02", 1), ("04", 3)):
            runs[f"{name}-{scene}"] = dict(
                raw=scores(1, 1, n),
                tracked=scores(1, 1, n),
                derived=audit_events([e] * n, [e]),
            )
    result = summarize(runs)["yolox"]
    assert result["person"]["recall"] == 0.5
    assert result["derived_events"] == result["by_kind"]["entry"] == scores(2, 2, 4)


def test_target_individual_metrics():
    exact = dict(precision=0.7, recall=0.7, f1=0.7)
    assert passes(exact)
    for key in exact:
        for v in [0.699999, None, float("nan")]:
            assert not passes({**exact, key: v})
    assert not passes({})
    assert not report([], [])["meets_threshold"]


def test_fence_weak_transitions():
    z = Zone(
        name="strip",
        kind="fence",
        points=[(0.3, 0.2), (0.8, 0.2), (0.8, 0.8), (0.3, 0.8)],
    )
    rule = Spatial([z])

    def visit(t, x, score=0.15):
        return [e.kind for e in rule.update(1, t, (x, 0.5), score=score)]

    assert not visit(0, 0.1, 0.8)
    assert visit(0.1, 0.55, 0.8) == ["fence entry"]
    assert not visit(0.2, 0.2)
    assert not visit(0.28, 0.2)
    assert not visit(0.4, 0.55)
    assert not visit(0.5, 0.2)
    assert visit(0.62, 0.2) == ["fence exit"]
    assert visit(0.66, 0.5, 0.8) == ["fence entry"]
    assert not visit(0.7, 0.1)
    assert not visit(2, 0.1)


def test_decoder():
    net = SimpleNamespace(get_inputs=lambda: [SimpleNamespace(name="input")])
    d = YoloX.__new__(YoloX)
    d.net = net
    d.config = defaults().model_copy(update={"model": "weights/yolov8s.onnx"})
    tensor = np.zeros((1, 84, 8400), dtype=np.float32)

    def run(_, args):
        blob = args["input"]
        np.testing.assert_allclose(
            blob[0, :, 200, 0], np.array([30, 20, 10]) / 255, rtol=1e-6
        )
        return [tensor]

    net.run = run
    image = np.full((160, 320, 3), (10, 20, 30), np.uint8)
    assert not d.detect(image)
    tensor[0, :5, 0] = [320, 320, 200, 100, 0.3]
    assert not d.detect(image)
    assert d.analyze(image, tracking=True)[0][0].xyxy == (110, 55, 210, 105)
    with pytest.raises(ValueError):
        d.analyze(image, True)
    tensor = np.zeros((1, 85, 8400))
    with pytest.raises(ValueError):
        d.detect(image)


def test_screen_api(tmp_path):
    with TestClient(create(tmp_path)) as api:
        assert api.get("/api/benchmarks").json() == []
        e = dict(zone="A", kind="crossing", time=0.5, scene="example")
        row = report([e], [e])
        assert row["features"]["line"]["tp"] == 1
        path = tmp_path / "reports/v13/score-test.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                dict(
                    independent=False,
                    model="fixture",
                    confidence=0.45,
                    buffer=15,
                    development=row,
                    validation=row,
                )
            )
        )
        scores = api.get("/api/benchmarks").json()
        assert (
            len(scores) == 2
            and scores[0]["precision"] == 1
            and "cases" not in scores[0]
        )
        path.write_text("{")
        assert api.get("/api/benchmarks").status_code == 422


def test_diagnosis():
    assert diagnose({"status": "duplicate"}, {}) == "duplicate"
    assert (
        diagnose(
            {"status": "missed", "kind": "presence"},
            dict(raw_frames=3, track_frames=2, max_visit=0.84, dwell=2),
        )
        == "short tracked visit"
    )
