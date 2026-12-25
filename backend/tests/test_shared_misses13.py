import pytest

from scripts.shared_misses13 import closest, shared


def test_best_overlap_before_assignment():
    ref = (0, 0, 10, 10)
    assert closest(ref, []) == 0
    assert closest(ref, [((10, 0, 20, 10), 0.9), ((0, 0, 5, 10), 0.11)]) == 0.5


def test_shared_requires_every_model():
    visit = {
        "scene": "test",
        "zone": "zone",
        "time": 2,
        "frames": 51,
        "height": 17,
        "label": "1",
        "raw": 0,
    }
    results = {
        m: {"visits": [visit.copy()]}
        for m in ("yolox", "yolox_m", "yolo11s", "yolov8s", "yolov8n")
    }
    assert len(shared(results)) == 1
    results["yolox_m"]["visits"][0]["raw"] = 1
    assert not shared(results)
    del results["yolox_m"]
    with pytest.raises(ValueError, match="Incomplete"):
        shared(results)
