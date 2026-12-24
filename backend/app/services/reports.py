"""Local development comparisons. No access to arbitrary media or filenames."""

import csv
import io
import json
import math


def density_comparison(root):
    """Return validated aggregate rows only, never raw CSV cells or footage."""
    from .evaluation import scores

    path = root / "reports/v13/holdout/density.csv"
    if not path.is_file():
        return []
    result = []
    keys = set()
    references = {}
    with path.open(encoding="utf8", newline="") as f:
        for item in csv.DictReader(f):
            scene, mode = item["scene"], item["mode"]
            if (
                scene
                not in {"MOT17-09", "MOT20-01", "MOT20-02", "MOT20-03", "MOT20-05"}
                or mode not in {"standard", "crop"}
                or (scene, mode) in keys
            ):
                raise ValueError("Invalid comparison group")
            keys.add((scene, mode))
            n, recall = float(item["mean_boxes"]), float(item["box_recall"])
            tp, fp, fn, visits, switches = (
                int(item[k]) for k in ("tp", "fp", "fn", "visits", "switches")
            )
            if (
                not math.isfinite(n)
                or n < 0
                or not 0 <= recall <= 1
                or min(tp, fp, fn, switches) < 0
                or tp + fn != visits
            ):
                raise ValueError("Invalid comparison values")
            if references.setdefault(scene, (n, visits)) != (n, visits):
                raise ValueError("Inconsistent reference counts")
            result.append(
                dict(
                    scene=scene,
                    mode=mode,
                    mean_boxes=n,
                    box_recall=recall,
                    switches=switches,
                    visits=visits,
                    **scores(tp, tp + fp, visits),
                )
            )
    if not result or len(keys) != 2 * len(references):
        raise ValueError("Incomplete recording comparison")
    return result


def visit_comparison(root):
    """Expose only aggregate counts from the two fixed MOT17 development runs."""
    from .evaluation import scores

    results = []
    for name, rate in (("full", 30), ("long", 5)):
        path = root / "reports/v13/mot17" / f"{name}-visits.json"
        updated = path.with_name("updated-" + path.name)
        if updated.is_file():
            path = updated
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf8"))
        summary = data["summary"]
        if (
            summary["independent_event_labels"] is not False
            or summary["sample_hz"] != rate
        ):
            raise ValueError("Unexpected report provenance")

        def count(n):
            if type(n) is not int or n < 0:
                raise ValueError("Invalid count")
            return n

        groups = {}
        for group in ("initial", "later"):
            item = summary[group]
            matched = count(item["matched"])
            total = count(item["reference"])
            if matched > total:
                raise ValueError("Too many matches")
            groups[group] = [matched, total]
        totals = summary["metrics"]
        tp, fp, fn = [count(totals[k]) for k in ("tp", "fp", "fn")]
        if (
            sum(g[0] for g in groups.values()) != tp
            or sum(g[1] for g in groups.values()) != tp + fn
        ):
            raise ValueError("Mismatched visit counts")
        timed = sum(count(data["scenes"][s]["time_only"]["tp"]) for s in ("02", "04"))
        if timed < tp or timed > min(tp + fp, tp + fn):
            raise ValueError("Invalid time-only count")
        changes = {}
        if path == updated:
            changes = {
                k: count(summary[k])
                for k in ("switches", "previous_switches", "previous_extras")
            }
        results.append(
            dict(
                hz=rate,
                timed=timed,
                **changes,
                **groups,
                **scores(tp, tp + fp, tp + fn),
            )
        )
    return results


def comparison(root):
    path = root / "reports/v12/comparison.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("versions", "kinds", "cases", "runs"):
        if not isinstance(data.get(key), list):
            raise ValueError("Missing report section")
    if not data["versions"] or not data["runs"]:
        raise ValueError("Incomplete comparison")
    return data


def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def report_csv(report, section):
    fields = {
        "cases": ["scene", "zone", "kind", "status", "expected", "actual"],
        "versions": [
            "version",
            "tp",
            "fp",
            "fn",
            "precision",
            "recall",
            "f1",
            "duplicates",
            "mae_seconds",
        ],
        "runs": [
            "scene",
            "frames",
            "duration",
            "upload_seconds",
            "wall_seconds",
            "active_seconds",
            "full_fps",
            "mean_ms",
            "cpu_percent",
            "ram",
            "source_bytes",
            "output_bytes",
            "incidents",
            "model",
            "hash",
        ],
    }[section]
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(fields)
    for row in report[section]:
        writer.writerow([safe_cell(row.get(k)) for k in fields])
    return out.getvalue()
