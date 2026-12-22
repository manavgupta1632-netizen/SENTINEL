"""Local development comparisons. No access to arbitrary media or filenames."""

import csv
import io
import json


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
