import pytest

from scripts.windows13 import measure, summarize, restore


def test_quarter_turns_preserve_geometry():
    assert restore((248, 10, 268, 60), "cw") == (10, 20, 60, 40)
    assert restore((20, 324, 40, 374), "ccw") == (10, 20, 60, 40)
    for turn in ("cw", "ccw"):
        assert restore((0, 0, 288, 384), turn) == (0, 0, 384, 288)


def test_size_bins_and_one_to_one_matching():
    truth = {"a": (10, 5, 20, 44), "b": (60, 5, 80, 45)}
    preds = [[(truth["a"], 0.8), (truth["a"], 0.7), (truth["b"], 0.35)]]
    samples = [(0, None, truth)]
    c = measure(samples, preds)
    assert c["small"] == c["larger"] == 1
    assert c["small_matched"] == 1 and c["larger_matched"] == 0
    assert summarize(c)["raw"]["fp"] == 1
    assert measure(samples, preds, 0.25)["matched"] == 2


def test_no_labels_and_truncated_predictions():
    samples = [(0, None, {})]
    assert summarize(measure(samples, [[]]))["raw"]["recall"] is None
    with pytest.raises(ValueError):
        measure(samples, [])


def test_fresh_tracker_per_window():
    box = (10, 10, 40, 80)
    samples = [(i / 5, None, {"a": box}) for i in range(3)]
    rows = [[(box, 0.9)]] * 3
    assert measure(samples, rows)["linked"] == 2
    assert not measure(samples[:1], rows[:1])["linked"]
