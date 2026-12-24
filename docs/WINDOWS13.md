# Additional CAVIAR development windows

## Scope and controls

Five four-second windows from existing CAVIAR sources, distinct from the prior nine development excerpts, share cameras and recordings with earlier work. Two shop views cover the same scene. These are development measurements. See [dataset notes](DATASET.md) and [earlier evaluation](V1.3_REPORT.md).

First decoded frame numbers were Browse1 250, Browse2 200, Walk1 400 and TwoEnterShop1front and TwoEnterShop1cor 150 each. Every fifth frame at nominal 25 Hz gave 100 images at 384 by 288 and 274 individual XML boxes. These are repeated observations, not unique people. XML indexing follows decoded frame number. Tracking uses presentation timestamps. MPEG offsets differ, so relative timestamps must agree within one source frame. Midpoint overlays were visually spot-checked for each excerpt. The masks, events and independent MOT evaluation were unchanged.

## Person detections

All checkpoints ran sequentially with one CPU inference thread at 640 input size. Timing includes image preparation, inference and box processing for 100 frames. It excludes loading, decoding, tracking and dashboard overhead. One-to-one box assignment requires IoU of at least 0.5. The small group uses a diagnostic cut at 40 native pixels in height. This does not measure physical distance.

| Model at 0.45 | Precision | Recall | Box F1 | Small matches / 139 | Larger matches / 135 | Seconds |
|---|---:|---:|---:|---:|---:|---:|
| YOLOX-S | 93.75% | 49.27% | 64.59% | 12 | 123 | 32.52 |
| YOLOX-M | 88.54% | 50.73% | 64.50% | 12 | 127 | 74.74 |
| YOLO11s | 99.13% | 41.61% | 58.61% | 1 | 113 | 34.11 |
| YOLOv8s | 97.62% | 44.89% | 61.50% | 2 | 121 | 33.25 |
| YOLOv8n | 99.14% | 41.97% | 58.97% | 0 | 115 | 13.20 |

At 0.25 confidence the same models scored 60.83%, 63.42%, 61.02%, 64.04% and 60.39% box F1 respectively. YOLOX-S recovered 11 more matches while unmatched boxes increased from 9 to 60. Keep the existing threshold.

## Orientation follow-up

The three steep lobby views contained 98 of the 139 small boxes. The corridor alone contained 120 of the 135 larger boxes. Size, orientation and scene therefore overlap. A visual check prompted a separate exploratory YOLOX-S replay on the 60 lobby images, rotating once per pass and mapping rectangles back before scoring at 0.45.

| Input | Matches / 99 | Unmatched predictions | Box F1 |
|---|---:|---:|---:|
| Original | 1 | 9 | 1.83% |
| Clockwise 90 degrees | 27 | 23 | 36.24% |
| Counterclockwise 90 degrees | 0 | 24 | 0% |

Clockwise rotation is a candidate for testing on other overhead recordings. It was chosen after inspecting this scene. No alert improvement can be inferred from these box scores.

## Separate event regression

Replayed existing full-frame caches for the original nine development clips at 0.45 confidence with buffer 21, overlap 0.15, coverage 0.8, edge support and start confirmation. The 38 derived events include four zone transitions. The matcher uses scene, zone, type and a half-second tolerance. It does not check identity. The three additional old validation excerpts contain only four line or fence events.

| Model | Movement / 5 | Line / 10 | Dwell / 13 | Fence / 6 | Zone / 4 | Extras | Event F1 | Validation matches / 4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLOX-S | 2 | 7 | 4 | 3 | 0 | 8 | 51.61% | 2 |
| YOLOX-M | 2 | 7 | 3 | 5 | 0 | 6 | 55.74% | 4 |
| YOLO11s | 2 | 6 | 3 | 5 | 0 | 1 | 58.18% | 4 |
| YOLOv8s | 2 | 5 | 3 | 3 | 0 | 3 | 48.15% | 2 |
| YOLOv8n | 2 | 5 | 3 | 4 | 0 | 2 | 51.85% | 3 |

All validation runs had zero extras. Every model missed the three Hall entries in Meet_Crowd and one Lobby entry in Browse1. Five of the eight YOLOX-S extras were Waiting zone transitions in Meet_WalkSplit. Review these windows against the source annotations next. No model change is justified for all features. These results cannot replace the separate MOT dwell benchmark or establish the 70% release target.

## Reproduce

Use the local sources, labels and checkpoints listed in scripts/windows13.py. The regression command also requires the earlier CAVIAR caches. From the repository root with the virtual environment active run

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
python -m scripts.windows13
python -m scripts.windows13 --orientation
python -m scripts.windows13 --regression
python -m pytest -q
~~~

The ignored reports/v13/window13 folder holds comparison.json, orientation.json and regression.json. Cached inference times come from the first run. The final evaluation guard excludes the holdout13 directory and known validation file hashes, including exact copies renamed elsewhere. Re-encoded copies still need manual provenance checks.
