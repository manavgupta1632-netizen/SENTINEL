# V1.3 evidence and performance checks

## Check of CAVIAR event evidence

The [width experiment](ZONE_AUDIT13.md) matched by clip, region, event kind and time. The new diagnostic reproduces all 19 predictions from the nine development clips and checks their temporary tracks against individual XML boxes using one-to-one matching at IoU ≥ 0.5. It looks back 12 frames for instantaneous events, the configured dwell interval for presence, or three seconds for stationary observations. Counts refer to available observations of the track. This check can flag a match for review. It cannot prove that a person was absent, or that an overlapping person performed the reference event.

| Clip | Prediction | Seconds | Overlapping observations | Previous score |
|---|---|---:|---:|---|
| Meet_Crowd | Line crossing | 4.00 | 0/3 | Extra |
| Meet_WalkSplit | Waiting exit | 3.20 | 0/4 | Extra |
| Meet_WalkSplit | Stationary | 4.44 | 0/75 | Extra |
| Meet_WalkSplit | Presence | 2.24 | 0/50 | Matched |
| Walk1-additional | Line crossing | 2.16 | 0/3 | Matched |

In Meet_Crowd the box contracted from 66 × 96 to 35 × 55 pixels between frames 99 and 100, lifting its base across the line. The Waiting exit followed a 0.56 s gap between observations and a width change from 67 to 31 pixels. The stationary event had sustained observations but no annotated person overlap. Time and zone alone gave credit to two unsupported alerts. Retain the original 16 matches and flag both for review. The other 14 have some overlap, which is insufficient to independently certify them.

## Full worker performance

The local FastAPI test client ran separate temporary databases on the two affected clips. YOLOX-S used 640 input, 0.45 confidence, one CPU inference thread, movement on, focus off and the width guard on. The script checked upload, saved regions, completion, pending JPEG evidence, decoded output frame count and cleanup. Wall time spans session submission through observed completion, including polling. RAM is sampled process RSS in MiB. CPU is process CPU time divided by elapsed time and logical CPU count. These short runs do not measure thermals, sustained throughput or browser rendering.

| Clip | Frames | Wall seconds | FPS | Mean ms/frame | CPU | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Meet_WalkSplit | 125 | 49.20 | 2.54 | 393.6 | 6.32% | 320.92 |
| Meet_Crowd | 120 | 45.86 | 2.62 | 382.1 | 6.32% | 324.45 |

Combined throughput was 245 frames in 95.05 seconds, about 2.58 FPS. The worker reproduced all three unmatched events and the Waiting presence match. No saved user configuration or database was changed.

## Further MOT20 recordings

We used original trajectory labels for MOT20-02 and MOT20-05 from [MOTChallenge](https://motchallenge.net/data/MOT20/). The first 30 seconds of each yielded 196 strict entry or exit changes across consecutive native frames in the central 40% of the image. At 5 Hz, the application rules applied directly to labelled boxes produced 54 and 106 transitions respectively. The width option preserved every event tuple on those inputs. Sampling and boundary handling differ from the strict reference. Equal output counts do not establish recall.

For the separate video replay we fixed the first 15 seconds of each at 5 Hz with the original two-second dwell and half-second matching tolerance. The [dwell matcher](HOLDOUT13.md) requires a consistent temporary track. Each entry or exit needs a one-to-one box match to the reference trajectory on the alert frame, the correct direction and a unique time match. Ground truth here is derived from trajectories, not independently authored event labels. These sequences belong to the public training split and may share settings with prior material.

| Input | Matched dwell / 181 | Extra dwell | Precision | Recall | Dwell F1 | ID switches |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 16 | 56 | 22.22% | 8.84% | 12.65% | 190 |
| Crop | 20 | 64 | 23.81% | 11.05% | 15.09% | 200 |
| Crop with width guard | 20 | 64 | 23.81% | 11.05% | 15.09% | 200 |

Every mode matched 15/104 entries or exits with nine extras, giving 62.50% precision, 14.42% recall and 23.44% F1. Crop improved box recall from 13.25% to 22.88% across 17,873 sampled annotations, but added eight unmatched dwell alerts. Crop matched 5/47 visits on 02 and 15/134 on 05. Keep the width guard optional and retain existing settings. The 70% release criteria remain unmet.

Frame numbers and box alignment were spot-checked at 0, 7 and 14 seconds on both recordings. Dense occlusion limits visual verification. Existing benchmark stamps are visible. Do not pool these short windows with the earlier clips to claim a change in application performance.

## Reproduction

Use the [local dataset layout](DATASET.md) and [previous guard replay](ZONE_AUDIT13.md). With the virtual environment active, run in PowerShell from the repository root.

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
python -m scripts.worker13
python -m scripts.residuals13
python -m scripts.fresh_labels13
python -m scripts.holdout_cache13 MOT20-02 MOT20-05
python -m scripts.followup13
python -m pytest -q
~~~

The ignored reports/v13/window13 directory stores worker13.json, residuals.json and unsupported.json. The holdout directory under reports/v13 stores fresh_labels.json and followup.json. The original three-clip replay remains separate. No new model or application default was introduced.
