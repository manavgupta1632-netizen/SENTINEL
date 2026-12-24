# V1.3 evidence review and scene comparison

## Review of the two disputed time matches

Replayed the [CAVIAR audit](FOLLOWUP13.md) against the original XML trajectories. Checked decoded frames 7, 28 and 56 in Meet_WalkSplit and 52–54 in Walk1-additional. The Walk1 excerpt starts at source frame 245. The reference label is local to its recording.

* **Waiting presence at 2.24 s is unsupported.** The reference foot point for label 1 is inside the rectangle from frames 0 through 50, reaching two seconds. Track 0 never overlaps that label in any of 50 observations. At the alert the predicted base is 45 pixels above the reference. Treat this as an incorrect association for review even though the original scorer accepts its timestamp.
* **Walk1 crossing at 2.16 s is plausible.** Label 1 crosses the horizontal line at y=205 between frames 51 and 52. Track 2 covers 100%, 93.75% and 97.83% of that box in frames 52–54. The predicted box extends beyond the reference. Its intersection over union reaches only 0.414, below 0.5. At the alert the base differs by half a pixel. Three observations cannot establish continuous correspondence with certainty.

The original comparison used 38 reference events and 19 predictions. Withdrawing credit adds one miss and one extra per disputed match. These are sensitivity calculations. They neither change the original score nor certify the other matches.

| Scenario | Matched | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Original time matching | 16 | 84.21% | 42.11% | 56.14% |
| Withhold presence credit | 15 | 78.95% | 39.47% | 52.63% |
| Withhold both | 14 | 73.68% | 36.84% | 49.12% |

## Density and event reliability

Each row uses the same 15-second window at 5 Hz in both modes. Density is the average number of annotated pedestrians per sampled image, including partially hidden people. Camera height, box size, motion, visibility and lighting vary. These five windows cannot isolate the effect of density. Results are from the preserved [first three](HOLDOUT13.md) and [next two](FOLLOWUP13.md) evaluations.

| Recording | People/frame | Standard box recall | Crop box recall | Crop dwell matches | Standard dwell F1 | Crop dwell F1 |
|---|---:|---:|---:|---:|---:|---:|
| MOT17-09 | 10.1 | 71.69% | 72.62% | 1/11 | 15.38% | 15.38% |
| MOT20-02 | 41.9 | 40.41% | 54.78% | 5/47 | 11.43% | 13.16% |
| MOT20-01 | 45.9 | 32.50% | 43.84% | 9/53 | 23.38% | 23.38% |
| MOT20-03 | 86.3 | 28.29% | 44.15% | 26/66 | 34.48% | 43.70% |
| MOT20-05 | 196.4 | 7.47% | 16.09% | 15/134 | 13.11% | 15.87% |

Box recall decreased sharply at the highest density. Event performance varied even with good box recall. On the least crowded recording, crop mode still produced 75 ID switches and missed ten visits. None of the five windows met the event target. No model, thresholds or live defaults changed.

## Full station video benchmark

MOT20-01 at 960 × 540, 25 Hz and 17.16 seconds ran at native cadence in a temporary FastAPI database. YOLOX-S used one inference thread, 640 input, confidence 0.45, full-frame processing, movement enabled and the optional width guard enabled. This is a performance check separate from the 5 Hz accuracy runs.

The 429 frames took 175.48 seconds from session submission to observed completion. Throughput was 2.44 FPS with a mean of 409 ms per frame. The worker reported 6.38% process CPU normalized across logical processors and a sampled RSS peak of 368.81 MiB. Upload took a separate 0.17 seconds. The first 101 frames averaged 2.33 FPS. Subsequent 100-frame intervals averaged 2.58, 2.40 and 2.43 FPS. Sampled process peak increased by about 2.18 MiB after frame 101. Polling and concurrent diagnostic tasks can affect these measurements.

All 429 rendered frames decoded. The test checked pending JPEG evidence for the 78 observations, counted 54 review incidents and checked temporary cleanup. Counts do not represent confirmed incidents. This run does not establish sustained thermal behaviour or long-duration memory stability. At these settings 25 FPS real-time processing is out of reach. Use recorded clips for the prototype demonstration.

## Reproduce

Use the [follow-up inputs and cached outputs](FOLLOWUP13.md#reproduction) and the original holdout scores. In the active virtual environment from the repository root run

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
python -m scripts.diagnostics13
python -m scripts.long_worker13
python -m pytest -q
~~~

The ignored reports/v13/window13 directory contains disputed.json and sensitivity.json. The reports/v13/holdout directory contains density.csv and long_worker.json. Fresh event-level labels are still needed before a release decision.
