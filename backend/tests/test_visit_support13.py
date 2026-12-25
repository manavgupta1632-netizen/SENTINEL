import pytest

from scripts.visit_support13 import summarize


@pytest.mark.parametrize(
    ("raw", "strong", "track", "stage"),
    [
        (False, False, None, "no proposal match"),
        (True, False, None, "no activation match"),
        (True, True, None, "no tracked match"),
        (True, True, 0, "inspect coverage and geometry"),
    ],
)
def test_window(raw, strong, track, stage):
    result = summarize([(12, raw, strong, track)])
    assert result["stage"] == stage
    assert result["tracked"] == int(track is not None)


def test_multiple_ids():
    result = summarize([(20, True, True, 0), (24, True, True, 4), (22, True, False, 4)])
    assert result["tracks"] == {0: 1, 4: 2}
    assert result["stage"] == "multiple track IDs"
    assert result["height"] == 22
    with pytest.raises(ValueError, match="Empty"):
        summarize([])
