from scripts.overlap_transfer13 import continuity, reason, summarize


def test_missing_reference_resets_but_unmatched_does_not():
    box = (0, 0, 10, 39)
    labels = [{1: box}, {1: box}, {1: box}, {}, {1: (0, 0, 10, 40)}]
    pairs = {0: {1: 0}, 1: {}, 2: {1: 3}, 3: {}, 4: {1: 7}}
    assert continuity(labels, pairs) == {
        "continuous": 1,
        "small_hits": 2,
        "small_total": 3,
    }


def test_pool_counts_before_scoring():
    def row(tp, fp, fn):
        values = {"tp": tp, "fp": fp, "fn": fn}
        return {
            "events": values,
            "tracked": values,
            "switches": 1,
            "continuous": 1,
            "small_hits": 0,
            "small_total": 2,
        }

    pooled = summarize(iter([row(1, 0, 0), row(0, 2, 4)]))
    assert pooled["events"]["f1"] == 0.25
    assert pooled["tracked"]["recall"] == 0.2
    assert pooled["continuous"] == 2


def test_support_categories():
    v = {"matched": False, "samples": 11, "supported": 5, "best_track_samples": 4}
    assert reason(v) == "sparse"
    v["supported"] = 6
    assert reason(v) == "split"
    v["best_track_samples"] = 6
    assert reason(v) == "other"
    v["matched"] = True
    assert reason(v) == "matched"
