import pytest

from scripts.mot15_review import band, scale


def test_scale_origin_fractional_and_ignore():
    row = ["1", "2", "1", "3", "30.5", "40", "1"]
    assert scale(row, 0.5, 0.25) == (0, 2, (0, 0.5, 15.25, 10.5))
    row[-1] = "0"
    assert scale(row, 0.5, 0.25) is None


@pytest.mark.parametrize(
    ("height", "name"),
    [(39.9, "under40"), (40, "40to99"), (99.99, "40to99"), (100, "100plus")],
)
def test_band(height, name):
    assert band(height) == name
