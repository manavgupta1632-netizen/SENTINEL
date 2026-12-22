import cv2
import numpy as np
import pytest
from backend.app.vision.detection import YoloX, ROOT
from backend.app.core.settings import defaults
from backend.app.services.output import Writer, annotate, frames


def test_missing():
    with pytest.raises(ValueError):
        YoloX(defaults().model_copy(update={"model": "weights/missing.onnx"}))


def test_inference(tmp_path):
    if not (ROOT / defaults().model).exists():
        pytest.skip("Run scripts/model.py")
    d = YoloX(defaults())
    assert not d.detect(np.zeros((320, 640, 3), np.uint8))
    sample = ROOT / "datasets/basketball1.png"
    if not sample.exists():
        return
    p = tmp_path / "in.mp4"
    out = tmp_path / "out.mp4"
    writer = Writer(p)
    for i in range(5):
        writer.add(i / 10, cv2.imread(str(sample)))
    writer.close()
    stats = annotate(p, out, d)
    print(stats)
    assert len(list(frames(out))) == 5 and stats["boxes"] >= 5


def test_yolox_onnx_input_order():
    class Net:
        name = "input"

        def get_inputs(self):
            return [self]

        def run(self, _, inputs):
            blob = inputs["input"]
            assert blob.shape == (1, 3, 640, 640)
            assert blob[0, :, 0, 0].tolist() == [10, 20, 30]
            assert blob[0, :, -1, 0].tolist() == [114] * 3
            return [np.zeros((1, 8400, 85), np.float32)]

    model = YoloX.__new__(YoloX)
    model.net = Net()
    model.config = defaults()
    assert model.analyze(np.full((16, 32, 3), (10, 20, 30), np.uint8), True) == ([], [])
