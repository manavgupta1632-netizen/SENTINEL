from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone


def rule(kind="zone"):
    return Spatial(
        [
            Zone(
                name="test",
                kind=kind,
                points=[(0.4, 0.1), (0.9, 0.1), (0.9, 0.9), (0.4, 0.9)],
                dwell=2,
            )
        ]
    )


def test_resize_needs_translation():
    engine = rule()
    engine.update(1, 0, (0.35, 0.5), width=0.2)
    for t in [0.1, 0.2, 0.3]:
        assert not engine.update(1, t, (0.45, 0.5), width=0.4)
    assert engine.states[1, "test"].t == 0
    assert [e.kind for e in engine.update(1, 0.4, (0.55, 0.5), width=0.4)] == ["entry"]
    assert engine.update(1, 0.5, (0.35, 0.5), width=0.2)[0].kind == "exit"


def test_width_change_does_not_hide_vertical_or_fence_transitions():
    engine = rule()
    engine.update(1, 0, (0.35, 0.2), width=0.2)
    assert engine.update(1, 0.1, (0.45, 0.5), width=0.4)[0].kind == "entry"
    fence = rule("fence")
    fence.update(1, 0, (0.35, 0.5), width=0.2)
    assert fence.update(1, 0.1, (0.45, 0.5), width=0.4)[0].kind == "fence entry"


def test_resize_expiry_and_default_behaviour():
    engine = rule()
    engine.update(1, 0, (0.35, 0.5))
    assert engine.update(1, 0.1, (0.45, 0.5))[0].kind == "entry"
    engine.update(2, 0.2, (0.35, 0.5), width=0.2)
    assert not engine.update(2, 1.3, (0.45, 0.5), width=0.4)
    assert engine.states[2, "test"].start == 1.3
