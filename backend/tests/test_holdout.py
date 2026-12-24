from scripts.holdout13 import references
from scripts.mot_long13 import assess


def test_native_width_and_25hz_reference():
    inside = {5: (260, 12, 320, 80)}
    edge = {5: (140, 0, 160, 60)}
    assert references([inside] * 50, 586, 25) == []
    assert references([inside] * 52 + [{}] + [inside] * 51, 586, 25) == [
        (5, 50),
        (5, 103),
    ]
    assert references([edge] * 51, 500, 25) == []


def test_25hz_half_second_match_and_duplicate():
    pairs = {i: {5: 3} for i in range(0, 51, 5)}
    result = assess([(5, 50)], [(3, 62), (3, 63)], pairs, fps=25)
    assert result["metrics"]["tp"] == 1
    assert result["extra_seconds"] == [63 / 25]
    assert result["visits"][0]["samples"] == 11
    assert not assess([(5, 50)], [(3, 63)], pairs, fps=25)["metrics"]["tp"]
