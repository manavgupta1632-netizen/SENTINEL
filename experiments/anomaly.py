"""Optional offline diagonal Gaussian baseline. No identity or decision outputs."""

import numpy as np


def features(points):
    p = np.asarray(points, float)
    steps = np.linalg.norm(np.diff(p[:, 1:], axis=0), axis=1)
    dt = np.diff(p[:, 0])
    if len(dt) < 2 or min(dt) <= 0:
        raise ValueError("Use increasing video timestamps")
    return [
        np.mean(steps / dt),
        np.std(steps / dt),
        np.linalg.norm(p[-1, 1:] - p[0, 1:]) / max(steps.sum(), 1e-8),
    ]


def distance(train, test):
    x = np.array([features(p) for p in train])
    if len(x) < 2:
        raise ValueError("Need reference trajectories")
    return np.sum(((features(test) - x.mean(0)) / np.maximum(x.std(0), 0.01)) ** 2)
