# SENTINEL V1.3 | Academic evaluation closeout

**Decision — close the development study and retain the local demonstration configuration. Independent accuracy acceptance remains open.** The minimum is 70% each for event precision, recall and F1. Current evidence does not meet it. No deployment approval, GitHub release or independent final score is implied.

## What to demonstrate

Use start.cmd for local, human-reviewed demonstrations. Keep YOLOX-S on CPU at confidence 0.45 and ByteTrack buffer 21 with overlap 0.15 for the reference configuration. Leave crop and experimental filtering optional. The dashboard supports recording review, zone editing, trajectories, explanations, evidence and grouped incidents. Movement observations are rule-based. Fence observations indicate simulated region occupancy. Neither feature has independent site validation. Firearm assessment remains hidden and unvalidated.

## Results by workload

| Development workload | Matches / references | Extras | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| CAVIAR mixed events, standard | 16/38 | 8 | 66.67% | 42.11% | 51.61% |
| MOT15 midline crossings | 7/11 | 0 | 100% | 63.64% | 77.78% |
| MOT15 two-second visits, baseline | 4/13 | 8 | 33.33% | 30.77% | 32.00% |
| Five MOT17/20 views, full frame visits | 46/311 | 102 | 31.08% | 14.79% | 20.04% |
| Same five views with crop processing | 56/311 | 107 | 34.36% | 18.01% | 23.63% |

These are separate development workloads with derived spatial and temporal references. Do not pool them or use repeated observations as independent people. The MOT15 two-clip person box recall of 486/575 (84.52%) does not measure event accuracy. A CAVIAR audit flagged two credited events for review, including one unsupported visit. Historical scores remain unchanged.

## Accounting for all 255 missed crop-mode visits

Five fixed-camera recordings, 15 seconds each, 5 Hz sampling, two seconds in the central 40% of the view. Scoring requires one matching track on at least half the sampled visit and an alert within half a second. The replay reconciled each visit to the earlier scorecard.

| Observed evidence | Misses |
|---|---:|
| Sparse track coverage and fewer than half the samples matched any available proposal | 120 |
| Enough proposal samples but insufficient accepted detections and tracked matches | 56 |
| Enough accepted detections but insufficient tracked matches | 34 |
| Enough tracked matches split across IDs | 13 |
| Sufficient single-ID support, nearest same-track alert late | 19 |
| Sufficient single-ID support, nearest same-track alert early | 2 |
| Sufficient single-ID support, no same-track alert | 11 |

Of the 210 sparse visits, 120 had median annotated visibility below 50%, versus 2 of the 56 credited visits. The two counts of 120 describe different conditions and need not refer to the same visits. Visibility is associated with failure here. These counts cannot establish causality. An alert elsewhere on the same track may belong to another visit.

## Configuration and release decision

Lowering tracker overlap to 0.10 reduced MOT15 ID changes from 40 to 32. On the five other views with crops it increased them from 484 to 528, lost one net visit and added two extras. Retain 0.15. Five cached detectors failed to sustain a single track over 80% of any of nine difficult CAVIAR visits. No replacement checkpoint or custom training was adopted.

Use prerecorded demonstrations. A previous single-thread station benchmark needed 175.48 seconds for 17.16 seconds of footage and 368.81 MiB peak process RSS. Hardware and scene complexity affect throughput. Real-time suitability remains unverified.

## Reproduce and hand off

From the repository root with the project Python environment active, run the following with the local MOT17/20 archives, recordings and inference caches described in [dataset notes](DATASET.md).

    python -m scripts.overlap_transfer13
    python -m scripts.closure13
    python -m pytest -q
    cd frontend
    npm.cmd run build
    npm.cmd test -- --workers=1

The per-visit records remain local under reports/v13/holdout/closure.json. See [diagnostics](DIAGNOSTICS13.md), [test report](TEST_REPORT.md), [evaluation protocol](EVALUATION.md) and [DATA-01](MANUAL_TASKS.md). The final manifest was absent. No final evaluation was run. MOT15 development folders and known checksums are now excluded from final scoring.

For independent acceptance, reserve unseen recording groups with exhaustive human-reviewed event intervals and fully reviewed negatives. Keep the current benchmark frozen. A separate research phase can assess firearm dataset permissions, supported classes, ordinary-object controls and review requirements. Do not present firearm capability in the main demonstration.

Verification completed locally. The full backend suite passed 140 tests in 80.05 seconds with two existing warnings. After extending MOT15 isolation, 17 focused tests passed with one warning. The frontend production build passed with lucide-react directive warnings. All seven browser tests passed using one worker in 1.5 minutes. The closure replay accounted for 311 visits. No independent final score was produced.
