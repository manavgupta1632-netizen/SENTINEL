# CAVIAR zone transition audit

## What the recordings show

We replayed the three affected CAVIAR development clips with YOLOX-S at 0.45. We independently checked bottom-center membership in the source XML rectangles, requiring consecutive annotated frames on opposite sides. This diagnostic excludes the application's boundary margin. We kept the [original regression references](WINDOWS13.md) unchanged. Four annotated frames were visually spot-checked with labels and proposals overlaid.

| Area | Frozen entry times (s) | Strict rectangle entry times (s) | Original proposal matches near each entry | Clockwise proposal matches |
|---|---|---|---|---|
| Hall | 2.20, 2.52, 4.60 | 2.16, 2.48, 4.56 | 0/25, 0/25, 0/18 | 0/25, 1/25, 1/18 |
| Lobby | 2.24 | 2.24 | 0/25 | 25/25 |

Each window covers up to 12 frames before and after the strict change. Matching requires one-to-one IoU ≥ 0.5. Proposal counts include detector outputs down to 0.10. None of the rotated Hall matches reached 0.45. A 90-degree clockwise replay of 370 frames at 25 Hz restored the Lobby entry at 2.36 s with the same track matched across all 25 samples. This retrospective experiment tested one zone per clip. Rotation remains outside the application.

In Waiting, the XML box for label 2 enters at 1.84 s and exits at 2.36 s by strict arithmetic. Its center is only one pixel inside the left edge for much of that interval. The original 0.004 margin is about 1.54 horizontal pixels. Treat the visit as ambiguous. All five baseline predictions at 0.80, 1.84, 2.20, 3.20 and 4.60 s came from temporary track 2. The numeric track ID is unrelated to the XML ID. No prediction matched any labelled person at IoU ≥ 0.5 within its surrounding window. The left edge stayed approximately fixed while the right edge moved back and forth.

## Opt-in change

The optional zone rule defers a side change when box width changes by at least 30% of the larger width, center motion is consistent with one fixed horizontal endpoint within 10% of the larger width, and normalized horizontal displacement exceeds vertical displacement. It does not refresh the old observation on ambiguous samples. Normal one-second expiry applies. A genuine crossing accompanied by a change in apparent width may be delayed or lost. Line and fence decisions are unchanged.

The local API setting `zone_resize_guard` defaults to false. To test it, retrieve the full settings object using GET /api/config, set that field to true and submit the complete object using PUT /api/config before a new analysis. Set it back to false to disable. No dashboard toggle was added. The evaluation runner accepts the same configuration.

## Paired results

| YOLOX-S development events | Original | Guard |
|---|---:|---:|
| Correct / 38 | 16 | 16 |
| Missed | 22 | 22 |
| Extra | 8 | 3 |
| Precision | 66.67% | 84.21% |
| Recall | 42.11% | 42.11% |
| F1 | 51.61% | 56.14% |

The rule removed four Waiting transitions and one related repeat-visit alert. The Waiting exit at 3.20 s, a stationary observation at 4.44 s and a line crossing in Meet_Crowd at 4.00 s remain unmatched. YOLOv8s extras fell from three to one. The three other models retained their counts. All five models retained their previous results on the four validation events, which cover lines and fence transitions only. The orientation experiment and width rule were tested separately. No combined gain is claimed.

On the earlier three MOT clips the same 5 Hz rule replay produced identical event tuples with and without width checks. The labelled input produced 37 entries, 45 exits, 40 crossings and 124 presence observations. Tracked input produced 18 entries, 15 exits, 24 crossings and 79 presence observations. This is an output consistency check. The label replay uses sampled points and application rules, unlike the native-frame dwell benchmark. It is not an independent accuracy estimate.

## Reproduce

Use the existing local CAVIAR and MOT caches described in [the coverage report](WINDOWS13.md) and [the holdout report](HOLDOUT13.md). Run from the repository root in the active virtual environment.

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
python -m scripts.zone_trace13
python -m scripts.zone_trace13 --rotate
python -m scripts.windows13 --regression
python -m scripts.windows13 --guard
python -m scripts.zone_guard13
python -m pytest -q
~~~

The local reports/v13/window13 folder contains zone_trace.json, zone_rotated.json, regression.json and guard.json. The paired MOT output is reports/v13/holdout/zone_guard.json.
