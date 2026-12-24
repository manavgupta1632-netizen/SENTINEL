"""Evaluate fixed settings on two further MOT20 sequences without retuning."""

import json
from scripts.holdout13 import FOLLOWUP, OUT, load_scene, score, scores
from scripts.fresh_labels13 import replay
from backend.app.services.evaluation import event_metrics


def transitions(refs, trace, fps=25):
    def event(label, frame, kind):
        return dict(scene=str(label), zone="Center", kind=kind, time=frame / fps)

    reference = [event(*item) for item in refs]
    predictions = []
    for track, frame, kind in trace.get("transitions", []):
        label = next((k for k, v in trace["pairs"][frame].items() if v == track), None)
        predictions.append(event(label, frame, kind))
    return event_metrics(reference, predictions, None)


def run(scene):
    data, labels, refs = load_scene(scene)
    native = replay(labels, data["width"], data["height"])["native"]
    runs = {}
    for name, mode, guard in [
        ("standard", "off", False),
        ("crop", "crop", False),
        ("crop_guard", "crop", True),
    ]:
        trace = {}
        result = score(data, labels, refs, mode, trace=trace, resize_guard=guard)
        result["transitions"] = transitions(native, trace)
        runs[name] = result
        print(scene, name, result["events"], result["transitions"], flush=True)
    return runs


def pooled(scenes):
    summary = {}
    for mode in next(iter(scenes.values())):
        rows = [r[mode] for r in scenes.values()]
        summary[mode] = dict(switches=sum(r["switches"] for r in rows))
        for metric in ("events", "transitions", "detector"):
            tp, fp, fn = [sum(r[metric][k] for r in rows) for k in ("tp", "fp", "fn")]
            summary[mode][metric] = scores(tp, tp + fp, tp + fn)
    return summary


if __name__ == "__main__":
    scenes = {s: run(s) for s in FOLLOWUP}
    summary = pooled(scenes)
    (OUT / "followup.json").write_text(
        json.dumps(dict(scenes=scenes, summary=summary), indent=2)
    )
    print(summary)
