import pytest

from scripts.closure13 import diagnose


@pytest.mark.parametrize(
    ("accepted", "available", "expected"),
    [
        (5, 5, "proposal coverage sparse"),
        (5, 6, "proposal coverage sufficient only"),
        (6, 6, "accepted coverage sufficient"),
    ],
)
def test_sparse(accepted, available, expected):
    assert diagnose("sparse", accepted, available, [None] * 11, [], 25) == expected


@pytest.mark.parametrize(
    ("offsets", "expected"),
    [
        ([], "no same-track alert"),
        ([15], "competing match"),
        ([-16, 18], "early"),
        ([-45, 17], "late"),
    ],
)
def test_timing(offsets, expected):
    assert diagnose("other", 11, 11, [0] * 11, offsets, 30) == expected
