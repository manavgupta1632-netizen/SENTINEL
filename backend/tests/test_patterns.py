from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
import numpy as np


def exercise(xs, enabled=True, gap=0):
    z = Zone(
        name="Test",
        kind="zone",
        points=[(0.2, 0.2), (0.85, 0.2), (0.85, 0.9), (0.2, 0.9)],
        dwell=2,
    )
    engine = Spatial([z], movement=enabled)
    return [
        e.kind
        for i, x in enumerate(xs)
        for e in engine.update(2, i / 10 + (gap if i >= 20 else 0), (float(x), 0.6))
    ]


def test_stationary_and_gap():
    assert exercise([0.4] * 60) == ["presence", "stationary"]
    assert exercise([0.1] * 60) == []
    assert exercise([0.4] * 40, gap=4) == []
    assert exercise([0.4] * 60, False) == ["presence"]
    assert "stationary" not in exercise(np.linspace(0.3, 0.75, 60))


def test_visits():
    assert exercise([0.1] * 5 + [0.4] * 6 + [0.1] * 6 + [0.4] * 4) == [
        "entry",
        "exit",
        "entry",
        "repeat visit",
    ]
    assert "repeat visit" not in exercise([0.4] * 8 + [0.1] * 5 + [0.4] * 5)


def test_repeated_turns():
    xs = np.interp(np.arange(80), [0, 20, 55, 79], [0.41, 0.74, 0.24, 0.64])
    assert exercise(xs).count("repeated turns") == 1
    assert "repeated turns" not in exercise(xs, False)
    assert "repeated turns" not in exercise(xs[:40])
