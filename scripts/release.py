"""Run frozen development clips through the real application in temporary storage."""

import json
import logging
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from fastapi.testclient import TestClient
from backend.app.api.main import create
from backend.app.core.settings import ROOT, defaults
from backend.app.services.evaluation import audit_events
from backend.app.services.video import frames
from backend.app.services.reports import report_csv

SOURCE = ROOT / "reports/reliability"
DEST = ROOT / "reports/v13/worker"


def items(name, rows):
    return [dict(scene=name, zone=z, kind=k, time=t) for z, k, t in rows]


def evaluate_clip(name, row, clip, config=None, *, samples=None):
    with TemporaryDirectory() as temp, TestClient(create(Path(temp))) as c:
        if config is not None:
            c.put("/api/config", json=config.model_dump()).raise_for_status()
        data = clip.read_bytes()
        if hashlib.sha256(data).hexdigest() != row["hash"]:
            raise ValueError(f"Changed input {name}")
        start = perf_counter()
        res = c.post("/api/videos", files={"file": (clip.name, data)})
        res.raise_for_status()
        url = "/api/videos/" + res.json()["id"]
        uploaded = perf_counter() - start
        for z in row["zones"]:
            c.post(url + "/zones", json=z).raise_for_status()
        start = perf_counter()
        res = c.post(url + "/sessions")
        res.raise_for_status()
        session = "/api/sessions/" + res.json()["id"]
        last = -1
        until = start + 180
        while True:
            run = c.get(session).json()
            if samples is not None and run["frames"] != last and run["frames"]:
                samples.append(
                    dict(
                        frames=run["frames"],
                        seconds=perf_counter() - start,
                        peak_mib=run["ram"],
                    )
                )
            if run["status"] != "running":
                break
            if run["frames"] != last:
                last = run["frames"]
                until = perf_counter() + 180
            if perf_counter() > until:
                raise TimeoutError(name)
            sleep(0.25)
        wall = perf_counter() - start
        if run["status"] != "completed" or run["frames"] != row["frames"]:
            raise RuntimeError(run)
        events = c.get("/api/events").json()[::-1]
        for e in events:
            evidence = c.get(f"/api/events/{e['id']}/evidence")
            if e["status"] != "pending" or not evidence.content.startswith(b"\xff\xd8"):
                raise ValueError("Incomplete evidence")
        output = Path(temp) / "verify.mp4"
        output.write_bytes(c.get(session + "/output").content)
        if sum(1 for _ in frames(output)) != row["frames"]:
            raise ValueError("Incomplete output")
        result = {
            k: run[k]
            for k in (
                "frames",
                "cpu_percent",
                "output_bytes",
                "duration",
                "active_seconds",
                "ram",
                "model",
            )
        }
        result.update(
            scene=name,
            upload_seconds=uploaded,
            wall_seconds=wall,
            full_fps=run["frames"] / wall,
            mean_ms=1000 * wall / run["frames"],
            source_bytes=len(data),
            incidents=len(c.get("/api/incidents").json()),
            observed=[[e["zone"], e["kind"], round(e["time"], 3)] for e in events],
        )
        c.delete(url).raise_for_status()
        if c.get("/api/events").json():
            raise ValueError("Cleanup failed")
        return result


def summarize(base, prior, runs):
    truth = []
    old = []
    new = []
    for name, row in base.items():
        truth += items(name, row["reference"])
        old += items(name, row["observed"])
        new += items(name, runs[name]["observed"])
    versions = []
    for version, events in [("1.0", old), ("1.1", prior["events"]), ("1.3-dev", new)]:
        audit = audit_events(truth, events)
        versions.append(dict(version=version, **audit["metrics"]))
    kinds = []
    for kind in sorted({x["kind"] for x in truth + new}):
        kinds.append(
            dict(
                kind=kind,
                **audit_events(
                    [x for x in truth if x["kind"] == kind],
                    [x for x in new if x["kind"] == kind],
                )["metrics"],
            )
        )
    return dict(
        source="CAVIAR · development replay",
        scope="Derived event references · 0.5 s tolerance · fixed camera",
        versions=versions,
        kinds=kinds,
        cases=audit["cases"],
        runs=[{k: v for k, v in r.items() if k != "observed"} for r in runs.values()],
    )


def main():
    logging.getLogger("httpx").setLevel(logging.WARNING)
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    base = json.loads((SOURCE / "baseline.json").read_text())
    prior = json.loads((SOURCE / "v11-yolox-0.45-result.json").read_text())
    cfg = defaults()
    model = hashlib.sha256((ROOT / cfg.model).read_bytes()).hexdigest()
    runs = {}
    for name, row in base.items():
        clip = ROOT / "datasets/cctv/extra" / row["path"]
        if hashlib.sha256(clip.read_bytes()).hexdigest() != row["hash"]:
            raise ValueError(name)
        path = DEST / (name + ".json")
        if args.resume and path.exists():
            run = json.loads(path.read_text())
            if (run["model"], run["hash"], run["config"]) != (
                model,
                row["hash"],
                cfg.model_dump(),
            ):
                raise ValueError("Incompatible cache")
        else:
            run = evaluate_clip(name, row, clip)
            run.update(hash=row["hash"], config=cfg.model_dump())
            path.write_text(json.dumps(run, indent=2))
        runs[name] = run
        print(
            name,
            run["frames"],
            round(run["full_fps"], 2),
            len(run["observed"]),
            flush=True,
        )
    report = summarize(base, prior, runs)
    print(report["versions"], flush=True)
    temp = DEST / "comparison.tmp"
    temp.write_text(json.dumps(report, indent=2))
    temp.replace(DEST / "comparison.json")
    for section in ("cases", "runs", "versions"):
        (DEST / (section + ".csv")).write_text(
            report_csv(report, section), encoding="utf-8", newline=""
        )


if __name__ == "__main__":
    main()
