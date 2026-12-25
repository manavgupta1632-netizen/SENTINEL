# SENTINEL V1.3 evaluation summary

**Decision:** Keep the prototype for local, human-reviewed demonstrations. The requirement that event precision, recall and F1 each reach 70% on independent event labels is unmet. Use the current detector and keep experimental filters optional. No custom training or cloud processing was used for these comparisons.

## What the measurements establish

| Evaluation | Precision | Recall | F1 | Scope |
|---|---:|---:|---:|---|
| [YOLOX-S person boxes](WINDOWS13.md) | 93.75% | 49.27% | 64.59% | 274 boxes on 100 CAVIAR images |
| [CAVIAR events](ZONE_AUDIT13.md) | 66.67% | 42.11% | 51.61% | 38 development events, standard |
| [CAVIAR with width filter](ZONE_AUDIT13.md) | 84.21% | 42.11% | 56.14% | Same events, five fewer unmatched alerts |
| [Evidence sensitivity](DIAGNOSTICS13.md) | 78.95% | 39.47% | 52.63% | Scenario withholding one unsupported match |
| [First three MOT recordings](HOLDOUT13.md) | 45.57% | 27.69% | 34.45% | Crop, 130 derived visits |
| [Timing and buffer experiment](ASSOCIATION13.md) | 48.10% | 29.23% | 36.36% | Same 130 visits, six more ID switches |
| [Two further MOT recordings](FOLLOWUP13.md) | 23.81% | 11.05% | 15.09% | Crop, 181 derived visits |
| [Entry and exit check](FOLLOWUP13.md) | 62.50% | 14.42% | 23.44% | 104 changes, matched by direction, label and time |

These workloads use different references. No overall average is reported. A high box precision does not establish reliable visit detection. The CAVIAR event scorer checks time, type, zone and source. One credited presence had no overlap with the reference person over 50 observations. A disputed crossing had plausible visual support. Neither the annotations nor the recordings establish suitability for border operations.

## Application and hardware

The baseline supports movement patterns, virtual lines, prolonged presence and simulated fence regions. These observations require human interpretation. No validated firearm assessment is included. The [full station run](DIAGNOSTICS13.md#full-station-video-benchmark) took 175.48 seconds for 17.16 seconds of footage at one inference thread. Peak process RSS reached 368.81 MiB. This supports prerecorded demonstrations. Longer thermal stability and real-time operation are unverified.

## Verification and next decision

See [test results](TEST_REPORT.md), [five-scene comparison](DIAGNOSTICS13.md), [data provenance](DATASET.md) and [independent evaluation instructions](EVALUATION.md). For a release assessment, reserve new recording groups with independently reviewed positive and negative intervals. The five MOT recordings are now known evaluation material. Keep them out of the final release test. See DATA-01 in [manual tasks](MANUAL_TASKS.md).
See the [V1.3 closeout report](V13_CLOSEOUT.md) for the MOT15 comparison and final development decision.
