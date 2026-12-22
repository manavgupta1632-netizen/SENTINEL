import pytest
from backend.app.services.video import demo, frames
from backend.app.core.settings import defaults


def test_decode(tmp_path):
    p = tmp_path / "a.mp4"
    demo(p)
    assert [round(t, 2) for t, _ in frames(p)] == [i / 10 for i in range(100)]
    assert defaults().resolution == 640
    p.write_bytes(b"bad")
    with pytest.raises(ValueError):
        next(frames(p))
