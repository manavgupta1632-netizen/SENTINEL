"""One-to-one event matching and score-ranked box evaluation."""

import numpy as np
from scipy.optimize import linear_sum_assignment


def scores(tp, predicted, actual):
    return dict(
        tp=tp,
        fp=predicted - tp,
        fn=actual - tp,
        precision=tp / predicted if predicted else None,
        recall=tp / actual if actual else None,
        f1=2 * tp / (predicted + actual) if predicted + actual else None,
    )


def event_metrics(truth, pred, duration, tolerance=0.5):
    return audit_events(truth, pred, duration, tolerance)["metrics"]


def audit_events(truth, pred, duration=None, tolerance=0.5):
    """Return traceable one-to-one matches. Never infer a cause from a miss."""
    if tolerance < 0 or not np.isfinite(tolerance):
        raise ValueError("Invalid event tolerance")
    cost = np.full((len(truth), len(pred)), 1e9)
    for i, a in enumerate(truth):
        for j, b in enumerate(pred):
            delta = abs(a["time"] - b["time"])
            if (
                all(a[k] == b[k] for k in ("scene", "zone", "kind"))
                and delta <= tolerance
            ):
                cost[i, j] = delta
    ix = linear_sum_assignment(cost)
    matched = cost[ix]
    times = matched[matched < 1e9]
    r = scores(len(times), len(pred), len(truth))
    r.update(
        duplicates=int((cost < 1e9).any(axis=0).sum() - len(times)),
        mae_seconds=float(times.mean()) if times.size else None,
        false_alarms_per_hour=r["fp"] * 3600 / duration if duration else None,
    )
    links = {int(i): int(j) for i, j in zip(*ix) if cost[i, j] < 1e9}
    used = set(links.values())

    def case(e, status, expected, actual):
        return dict(
            scene=e["scene"],
            zone=e["zone"],
            kind=e["kind"],
            status=status,
            expected=expected,
            actual=actual,
        )

    cases = [
        case(
            e,
            "matched" if i in links else "missed",
            e["time"],
            pred[links[i]]["time"] if i in links else None,
        )
        for i, e in enumerate(truth)
    ]
    for j, e in enumerate(pred):
        if j not in used:
            cases.append(
                case(
                    e,
                    "duplicate" if (cost[:, j] < 1e9).any() else "extra",
                    None,
                    e["time"],
                )
            )
    return dict(metrics=r, cases=cases)


def iou(a, b):
    x, y, u, v = a
    l, t, r, s = b
    area = max(0, min(u, r) - max(x, l)) * max(0, min(v, s) - max(y, t))
    return area / max(1e-9, (u - x) * (v - y) + (r - l) * (s - t) - area)


def box_metrics(truth, pred):
    """Detection tuple: scene, frame, label, xyxy, track, score."""
    labels = sorted({a[2] for a in truth})
    aps = []
    total = 0
    links = []
    for label in labels:
        groups = {}
        for i, a in enumerate(truth):
            if a[2] == label:
                groups.setdefault(a[:2], []).append((i, a))
        ranked = sorted((a for a in pred if a[2] == label), key=lambda a: -a[5])
        for n in range(10):
            used = set()
            hits = []
            for b in ranked:
                candidates = [
                    (iou(a[3], b[3]), i)
                    for i, a in groups.get(b[:2], [])
                    if i not in used
                ]
                overlap, i = max(candidates, default=(0, -1))
                hit = overlap >= 0.5 + n * 0.05
                hits.append(hit)
                if hit:
                    used.add(i)
                    if n == 0 and truth[i][4] is not None and b[4] is not None:
                        links.append((b[0], b[1], truth[i][4], b[4]))
            if n == 0:
                total += len(used)
            tp = np.cumsum(hits)
            precision = tp / np.arange(1, len(tp) + 1)
            recall = tp / sum(map(len, groups.values()))
            aps.append(
                float(
                    np.mean(
                        [
                            precision[recall >= q].max(initial=0)
                            for q in np.linspace(0, 1, 101)
                        ]
                    )
                )
            )
    last = {}
    switches = 0
    for scene, frame, target, track in sorted(links):
        key = scene, target
        if key in last and last[key] != track:
            switches += 1
        last[key] = track
    return dict(
        **scores(total, len(pred), len(truth)),
        map50_95=float(np.mean(aps)) if aps else None,
        id_switches=switches if links else None,
    )
