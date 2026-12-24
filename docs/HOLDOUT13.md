# Independent recording check and timing audit

## Scope

Three public fixed-view recordings were held out from earlier SENTINEL configuration work. We froze the first 15 seconds, 5 Hz processing, center 40% of image width, full height, two-second dwell and ±0.5 second scoring tolerance before scoring. We did not change the model or tune settings on these results. The set is independent of project tuning. Pretraining overlap is unknown. The clips contain pedestrian activity and do not validate operational border surveillance.

At 5 Hz, 225 full-frame and 225 crop passes were shared across modes. YOLOX-S used 640 inputs, 0.45 activation and one CPU inference thread. No training or cloud processing was used. The raw videos include benchmark stamps on the MOT20 previews. The three windows contain 1,200 native frames and 10,672 sampled pedestrian boxes. The results below are for prolonged presence only.

## Results

| Mode | Matched / 130 | Extra | Missed | Precision | Recall | F1 | ID switches |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | 30 | 46 | 100 | 39.47% | 23.08% | 29.13% | 264 |
| Adaptive | 30 | 45 | 100 | 40.00% | 23.08% | 29.27% | 264 |
| Crop | 36 | 43 | 94 | 45.57% | 27.69% | 34.45% | 284 |
| Both | 36 | 43 | 94 | 45.57% | 27.69% | 34.45% | 284 |

| Scene | Reference | Standard matches | Crop matches | Crop extras | Crop F1 |
|---|---:|---:|---:|---:|---:|
| MOT17-09 pedestrian street | 11 | 1 | 1 | 1 | 15.38% |
| MOT20-01 station | 53 | 9 | 9 | 15 | 23.38% |
| MOT20-03 stadium exit at night | 66 | 20 | 26 | 27 | 43.70% |

Crop improved detection recall from 32.72% to 46.06% while reducing detection precision from 89.79% to 87.75%. All six additional event matches came from the stadium scene. At 5 Hz, the previous two development clips scored 31.30% event F1 in crop mode. The new 34.45% score describes a different scene mix and cannot demonstrate a software improvement. The 70% targets remain unmet.

The street clip had 72.62% box recall in crop mode but only one matched visit and 75 ID switches. Tracking continuity deserves closer investigation on separate development footage. Across the three clips, 23 of 67 visits already underway at frame zero matched, compared with 13 of 63 later visits. Counting starts at frame zero even if the person was present earlier.

## Reference verification

We checked file hashes, annotation metadata, native presentation timestamps and frame counts in each window. We converted one-based labelled boxes into clipped preview coordinates. We used active pedestrian annotations only. Two implementations independently calculated reference timestamps from the same labels, using consecutive-frame counters and grouping contiguous frame indices. Both found exactly the same 130 visits. The matcher requires one temporary track to overlap the labelled person at IoU ≥ 0.5 for at least half of sampled reference frames. Events are matched one-to-one within half a second at the source frame rate.

I inspected label overlays at 0, 7 and 14 seconds per scene. The boxes aligned with visible pedestrians in those samples. Crowding, occlusion and low resolution limit visual verification. The benchmark provides person boxes and trajectories. The zone and visit labels were derived by the project. There was no independent human annotation of dwell events. This comparison covers 45 seconds and should not be extrapolated to a false-alarm rate per hour.

## The 16 late development alerts

The audit used the original MOT17-02 and MOT17-04 labels and the prior selective crop run at 30 Hz. For each alert I inspected four labelled frames at the visit start, expected threshold, start of the final two-second window and actual alert. Several subjects were largely hidden at the reference start, so visual identity throughout a visit could not always be verified. The original annotation track stayed inside the zone on all 61 frames of each alert window. The system matched that label on 41–61 of those frames.

All 16 were late by 0.83–18.27 seconds, with a median of 3.40 seconds. They represented 15 distinct annotated visits. Two visits had already received a timely alert and one other received two late alerts under different IDs. That leaves 13 first late alerts and three repeats.

| Earliest failure for the 13 first late alerts | Count |
|---|---:|
| Too few overlapping detector proposals during the reference window | 4 |
| Too few one-to-one tracked matches | 6 |
| Matches fragmented across temporary IDs | 2 |
| Sufficient track support but late alert | 1 |

The evidence points to missed early detections and broken tracks as major contributors. It does not support shifting all timestamps. Keep all 16 unmatched under the frozen timing rule. The local CSV lists zero-based frames, reference and alert times, original track support and repeat status. Any future changes should be developed on other footage and checked on fresh recordings.

## Reproduce

See [source files](DATASET.md#independent-fixed-camera-recordings). From the repository root with the environment activated, run these in order. The timing audit requires the earlier development caches and both original recordings.

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
python -m scripts.holdout_cache13 MOT17-09 MOT20-01 MOT20-03
python -m scripts.holdout13
python -m scripts.stability13 combined
python -m scripts.verify13
python -m pytest -q
~~~

Outputs stay in the ignored reports/v13/holdout directory. comparison.csv contains the mode and scene scores, scores.json includes individual outcomes, timing16.csv lists the audited cases and the JPEG sheets show label overlays. Keep these local.
