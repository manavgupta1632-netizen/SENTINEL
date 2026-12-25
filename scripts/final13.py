"""One local operating point on human-labelled, unseen recordings only."""

import argparse
import json
from pathlib import Path
from scripts.evaluate import split, evaluate
from scripts.compare13 import passes
from scripts.screen13 import digest
from scripts.assets13 import MODELS
from backend.app.core.settings import defaults, ROOT
from backend.app.vision.objects import MODEL_SHA

from scripts.holdout_labels13 import HASHES as VALIDATION_HASHES

from scripts.mot15_review import SCENES as MOT15_SCENES

DEVELOPMENT_FOLDERS = ("cctv", "mot17", "fence", "holdout13", "mot15")


def final_inputs(rows, excluded):
    excluded = set(excluded).union(VALIDATION_HASHES.values())
    excluded.update(scene[-1] for scene in MOT15_SCENES.values())
    if any(
        not isinstance(row.get("group"), str) or not row["group"].strip()
        for row in rows
    ):
        raise ValueError("Set a recording group for every scene")
    scenes = split(rows)
    for row in scenes:
        if (
            row.get("independent_human_labels") is not True
            or "events" not in row
            or not row.get("zones")
        ):
            raise ValueError(
                "Require explicit independent human labels, events and zones"
            )
        path = Path(row["path"])
        if (
            not path.is_relative_to((ROOT / "datasets").resolve())
            or any(
                path.is_relative_to((ROOT / "datasets" / name).resolve())
                for name in DEVELOPMENT_FOLDERS
            )
            or digest(path) in excluded
        ):
            raise ValueError(
                "Use new local recordings outside CAVIAR and development sets"
            )
    if not any(r["events"] for r in scenes) or not any(not r["events"] for r in scenes):
        raise ValueError("Include both positive and fully annotated negative clips")
    return scenes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--model", choices=["yolox", *MODELS], required=True)
    parser.add_argument("--confidence", type=float, required=True)
    args = parser.parse_args()
    dest = ROOT / "reports/v13"
    if (dest / "final.json").exists():
        raise FileExistsError(
            "Final evaluation already exists. Preserve the frozen test result."
        )
    cfg = defaults()
    cfg.model = f"weights/{args.model}.onnx"
    cfg.confidence = args.confidence
    cfg = type(cfg).model_validate(cfg.model_dump())
    sha = digest(ROOT / cfg.model)
    if sha != (MODEL_SHA if args.model == "yolox" else MODELS[args.model][1]):
        raise ValueError("Checkpoint checksum mismatch")
    from scripts.mot13 import HASHES

    known = set(HASHES.values()) | {
        digest(p)
        for name in DEVELOPMENT_FOLDERS
        for p in (ROOT / "datasets" / name).rglob("*")
        if p.is_file()
        and p.suffix.lower()
        in {".mpg", ".mpeg", ".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"}
    }
    scenes = final_inputs(json.loads(args.manifest.read_text(encoding="utf8")), known)
    result = evaluate(scenes, cfg)
    result.update(
        checkpoint=sha,
        model=args.model,
        manifest_hash=digest(args.manifest),
        clips=[digest(Path(s["path"])) for s in scenes],
        meets_target=passes(result["events"]),
    )
    dest.mkdir(exist_ok=True, parents=True)
    with (dest / "final.json").open("x") as f:
        json.dump(result, f, indent=2)
    print(result)


if __name__ == "__main__":
    main()
