import numpy as np
import pytest
from pydantic import ValidationError
from backend.app.core.settings import Config, defaults
from backend.app.vision.detection import Box, YoloX
from backend.app.vision.focus import Focus
from backend.app.vision.tracking import ByteTracker


class Detector:
    def __init__(self, mode):
        self.config = defaults().model_copy(update={"focus_mode": mode})
        self.calls = []

    def analyze(self, image, *, tracking):
        assert tracking
        self.calls.append(image.shape[:2])
        return [Box((12, 20, 18, 33), 0.8), Box((0, 10, 6, 21), 0.9)], []


def test_crop_budget_mapping_and_duplicates():
    d = Detector("crop")
    focus = Focus.from_config(d.config)
    frame = np.zeros((100, 200, 3), np.uint8)
    weak = Box((62, 20, 68, 33), 0.2)
    strong = Box(weak.xyxy, 0.7)
    assert focus.apply(d, frame, [weak], 0) == [Box(weak.xyxy, 0.8)]
    assert focus.apply(d, frame, [], 0.1) == []
    assert focus.apply(d, frame, [strong], 0.2) == [strong]
    assert focus.apply(d, frame, [], 0.2) == []
    assert focus.apply(d, frame, [], 0.4) == [Box(weak.xyxy, 0.8)]
    assert d.calls == [(80, 100)] * 3


def test_adaptive_gating_keeps_original_score():
    d = Detector("adaptive")
    f = Focus.from_config(d.config)
    tr = ByteTracker()
    frame = np.zeros((100, 200, 3), np.uint8)
    boxes = [
        Box((72, 20, 78, 33), 0.4),
        Box((2, 20, 8, 33), 0.4),
        Box((100, 10, 130, 50), 0.4),
    ]
    for i in range(8):
        result = f.apply(d, frame, boxes, i / 10)
        assert [b.adaptive for b in result] == [i >= 4, False, False]
        linked = tr.update(result, 200, 100, i / 10)
        if i < 4:
            assert not linked
    assert len(linked) == 1 and linked[0].score == 0.4
    assert not d.calls
    assert f.apply(d, frame, boxes, 1.5) == boxes
    assert Focus.from_config(d.config).apply(d, frame, boxes, 0) == boxes


def test_invalid_region_and_default_off():
    cfg = defaults()
    assert cfg.focus_mode == "off"
    Config.model_validate(
        {**cfg.model_dump(), "focus_region": (0.25, 0.25, 0.30, 0.30)}
    )
    for region in ((0.7, 0, 0.2, 0.8), (0, 0, 1, 1.1), (0, 0, 0.01, 1)):
        with pytest.raises(ValidationError):
            Config.model_validate({**cfg.model_dump(), "focus_region": region})
    d = Detector("off")
    assert Focus.from_config(cfg).apply(d, np.zeros((10, 10, 3)), [], 0) == []
    assert not d.calls


def test_real_crop_smoke():
    from backend.app.core.settings import ROOT
    import cv2

    cfg = defaults().model_copy(update={"focus_mode": "both", "inference_threads": 1})
    path = ROOT / "datasets/basketball1.png"
    if not path.exists() or not (ROOT / cfg.model).exists():
        pytest.skip("local model or image missing")
    image = cv2.imread(str(path))
    detector = YoloX(cfg)
    boxes = Focus.from_config(cfg).apply(
        detector, image, detector.analyze(image, tracking=True)[0], 0
    )
    assert boxes
    assert all(
        0 <= x < r <= image.shape[1] and 0 <= y < s <= image.shape[0]
        for x, y, r, s in (b.xyxy for b in boxes)
    )
