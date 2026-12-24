# Tracking continuity at five samples per second

The [original evaluation](HOLDOUT13.md) defines the recordings, derived two-second visits and scoring protocol. All runs here reuse the same cached detections on one CPU thread. No model training, extra inference or change to dashboard defaults. Results cover prolonged presence only.

## Development replay

On MOT17-02 and MOT17-04, 121 of 151 baseline ID changes followed at least one missing one-to-one match. The other 30 were between adjacent samples. A missing match can reflect poor box overlap, occlusion or absence. It does not prove tracker failure.

| Experiment | Correct / 68 | Extra | ID switches | F1 |
|---|---:|---:|---:|---:|
| Crop baseline | 18 | 29 | 151 | 31.30% |
| Association threshold 0.25 | 19 | 31 | 155 | 32.20% |
| Activation and association 0.30 | 18 | 45 | 194 | 27.48% |
| IoU threshold 0.30 | 16 | 33 | 172 | 27.35% |
| Short buffer | 16 | 28 | 146 | 28.57% |
| Allow strong crop starts | 18 | 32 | 156 | 30.51% |
| Crop starts and association 0.25 | 19 | 33 | 160 | 31.67% |
| One-second buffer | 18 | 28 | 147 | 31.58% |
| Crop starts and one-second buffer | 18 | 32 | 155 | 30.51% |
| Confirm first sample at 5 Hz | 18 | 30 | 151 | 31.03% |
| Confirmation and one-second buffer | 18 | 29 | 147 | 31.30% |
| Immediate crop agreement | 18 | 33 | 170 | 30.25% |
| Agreement, confirmation and longer buffer | 18 | 32 | 170 | 30.51% |

I selected confirmation plus a longer buffer for validation because it preserved the event counts, reduced switches and reduced mean absolute timing error on matched events from 219 to 152 ms. The highest development F1 came with more extras and switches.

The candidate raises the lost-track buffer from 21 to 30 units of 1/30 second. It allows one prior observation up to 200 ms old instead of 100 ms. It requires an unambiguous overlap of at least 0.65 with an unassigned detection meeting the confidence threshold, a new ID and an in-zone prior foot point. It never shifts the alert timestamp. The scoring tolerance remains ±0.5 seconds.

## Validation on the three previous independent clips

The replay checked each baseline scene against its saved scores before running the single candidate. These recordings have been evaluated before. Future release decisions need fresh footage.

| Metric | Baseline | Candidate |
|---|---:|---:|
| Matched / 130 | 36 | 38 |
| Missed | 94 | 92 |
| Extra | 43 | 41 |
| Precision | 45.57% | 48.10% |
| Recall | 27.69% | 29.23% |
| F1 | 34.45% | 36.36% |
| ID switches | 284 | 290 |
| Mean absolute error on matched alerts | 263 ms | 181 ms |
| Likely repeat alerts | 12 | 12 |

Both additional matches came from the stadium. No previous match was lost. Station extras increased from 15 to 16 and stadium extras fell from 27 to 24. Street counts were unchanged. Keep the candidate experimental because tracking stability regressed and neither repeats nor street recall improved.

## Why 94 visits were missed

Each row counts a distinct group in the baseline. Support requires a one-to-one IoU match of at least 0.5 on at least half the sampled reference window. Available boxes are the merged inputs after crop filtering. Accepted boxes exclude recovery-only boxes and require sufficient confidence or adaptive or corroborated support.

| Earliest observed limitation | Visits |
|---|---:|
| Insufficient tracked support and insufficient available box overlap | 48 |
| Insufficient tracked support, enough available boxes but too few accepted | 10 |
| Enough accepted boxes but insufficient tracked support | 14 |
| Sufficient tracked support divided across IDs | 9 |
| One ID had enough support but no matching timely alert | 13 |

Of the 284 ID changes, 210 followed gaps and 74 occurred on adjacent samples. The repeat diagnostic assigns an alert to a label with at least six matches in its trailing two seconds and checks uninterrupted zone membership through any delay. It counts subsequent alerts for that same visit. These are diagnostic associations, not independent manual labels. Counts here are separate from the earlier 30 Hz timing audit.

## Reproduction

Use the existing development and [validation caches](HOLDOUT13.md) with the virtual environment active. Run from the repository root in PowerShell.

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
python -m scripts.association13
python -m scripts.association13 --validate
python -m pytest -q
~~~

Local results are in reports/v13/mot17/association13.json and reports/v13/holdout/association13.json. Each scene includes missed visit frames, label IDs and counts at each stage. Next compare detection coverage on separate development scenes, preserving the frozen matcher and reporting switches alongside event scores.
