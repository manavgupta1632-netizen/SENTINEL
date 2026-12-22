from backend.app.rules.movement import Reversal
from experiments.anomaly import distance


def test_reversal():
    def path(xs):
        return [(i / 10, x / 100, 0.5) for i, x in enumerate(xs)]

    straight = path(range(20, 70, 4))
    stop = path([50] * 12)
    turn = path([20, 24, 28, 32, 36, 40, 36, 32, 28, 24, 20])
    r = Reversal()
    assert not r.evaluate(1, straight) and not r.evaluate(2, stop)
    assert r.evaluate(3, turn)[0].explanation and not r.evaluate(3, turn)
    assert distance([straight, straight], turn) > distance(
        [straight, straight], straight
    )
