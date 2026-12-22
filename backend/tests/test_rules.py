from backend.app.rules.engine import Spatial
from backend.app.schemas.zone import Zone
import pytest

zone = Zone(
    name="Court", kind="zone", points=[(0.3, 0.2), (0.7, 0.2), (0.7, 0.8), (0.3, 0.8)]
)
line = Zone(name="Gate", kind="line", points=[(0.5, 0.2), (0.5, 0.8)])


def run(z, points):
    rule = Spatial(z)
    return [e.kind for i, p in enumerate(points) for e in rule.update(1, i / 10, p)]


def test_regions():
    assert Zone.model_validate_json(zone.model_dump_json()) == zone
    with pytest.raises(ValueError):
        Zone(name="x", kind="line", points=[(0, 0)] * 2)
    assert run([zone], [(0.2, 0.5), (0.301, 0.5), (0.2, 0.6)]) == []
    assert run(
        [zone, zone.model_copy(update={"name": "F", "kind": "fence"})],
        [(0.2, 0.5), (0.4, 0.5), (0.8, 0.5)],
    ) == ["entry", "fence entry", "exit", "fence exit"]
    assert run([zone], [(0.2, 0.5), (0.4, 0.5), (0.2, 0.5), (0.4, 0.5)]) == [
        "entry",
        "exit",
    ]


def test_lines():
    for points in [
        [(0.3, 0.2), (0.3, 0.8)],
        [(0.3, 0.1), (0.8, 0.1)],
        [(0.3, 0.4), (0.5, 0.4), (0.3, 0.5)],
    ]:
        assert not run([line], points)
    assert run([line], [(0.3, 0.5), (0.5, 0.5), (0.7, 0.5)]) == ["crossing"]
    r = Spatial([line])
    assert not r.update(1, 0, (0.1, 0.5)) and not r.update(1, 2, (0.8, 0.5))


def test_dwell():
    r = Spatial([zone.model_copy(update={"dwell": 1})])

    def visit(t, x=0.5):
        return [e.kind for e in r.update(2, t, (x, 0.4))]

    assert not visit(0) and not visit(0.6) and not visit(0.6)
    assert visit(1) == ["presence"] and not visit(1.5)
    assert visit(1.6, 0.8) == ["exit"]
    assert visit(2) == ["entry"] and visit(3) == ["presence"]
    assert not visit(5) and not visit(5.5)
    assert visit(5.6, 0.8) == ["exit"]
