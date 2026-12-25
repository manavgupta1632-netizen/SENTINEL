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

## Per-event association audit

Run `python -m scripts.support_audit13` after residuals13. The audit compares the replay against the guard scorecard, including simultaneous predictions, and writes reports/v13/window13/support_audit.json. It checks the final event window for at least one link to any annotated box. A link does not prove that the predicted person is the intended reference. Zero links trigger review, not automatic rejection.

| CAVIAR development subset | Original matches | Matches if flags withheld | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Presence | 4/13 | 3/13 | 75.00% | 23.08% | 35.29% |
| Crossing | 7/10 | 6/10 | 75.00% | 60.00% | 66.67% |
| All events | 16/38 | 14/38 | 73.68% | 36.84% | 49.12% |

The last three columns show sensitivity if both flagged predictions lose credit. Meet_WalkSplit presence had zero links in 50 observations. Walk1-additional crossing had zero in three but remains visually plausible as described above. Preserve historical scores. For fresh evaluation, independently label visits and associate predictions to the corresponding temporary annotation within each clip.

## Nine missed CAVIAR visits

Run `python -m scripts.visit_support13` with the original local XML, recordings, cached YOLOX-S proposals and guard.json. The replay checks recording hashes, frame counts and the multiset of all 13 reference visits including simultaneous arrivals. It writes reports/v13/window13/visit_support.json. Each row counts annotated frames over the inclusive dwell interval ending at the reference time. Per-frame assignment is one-to-one at IoU >= 0.5. Height is the median XML box height in pixels.

| Recording | XML label | Due (s) | Height | Proposal matches / frames |
|---|---:|---:|---:|---:|
| Walk2 | 1 | 2.00 | 27 | 10/51 |
| Walk2 | 2 | 2.00 | 25 | 2/51 |
| TwoEnterShop1front | 9 | 2.00 | 2 | 0/51 |
| TwoEnterShop1front | 8 | 3.84 | 20 | 3/51 |
| Meet_Crowd | 0 | 4.20 | 19 | 0/51 |
| Meet_Crowd | 1 | 4.52 | 24 | 0/51 |
| Browse1-additional | 2 | 3.00 | 17 | 0/76 |
| Walk1-additional | 4 | 3.00 | 18 | 0/76 |
| Walk1-additional | 5 | 3.00 | 15 | 0/76 |

All nine misses had zero matched boxes at confidence >= 0.45 and zero tracked matches. Even counting every cached proposal gave 15 matches across 534 annotated person-frames. The evidence points to detection or localization before dwell timing. IoU is sensitive to small errors on tiny boxes. Label 9 was 2 pixels tall and 3 to 5 pixels wide throughout these 51 frames in f2es1gt.xml. Retain it and flag visibility for independent review.

The disputed Meet_WalkSplit reference had 0/51 proposal matches. Each of the three TwoEnterShop1cor references had 76/76 strong matches and 75/76 tracked matches on a single ID. These development results do not establish the cause of misses on other recordings. Keep the baseline unchanged. Compare cached alternatives on identical windows and review visibility before changing thresholds.

## Paired checkpoint replay on the nine misses

Run `python -m scripts.visit_support13` then `python -m scripts.visit_compare13` using the local development assets, weights, guard report and cached predictions. Results go to reports/v13/window13/visit_comparison.json. All five replays reproduced the 13 reference windows. The subset below is fixed by the nine original YOLOX-S misses. Each column counts matches across 534 annotated person-frames using one-to-one IoU >= 0.5.

| Detector | Cached proposals | Confidence >= 0.45 | Tracked |
|---|---:|---:|---:|
| YOLOX-S | 15 | 0 | 0 |
| YOLOX-M | 24 | 1 | 1 |
| YOLO11s | 1 | 0 | 0 |
| YOLOv8s | 6 | 0 | 0 |
| YOLOv8n | 0 | 0 | 0 |

Only TwoEnterShop1front label 8 had a tracked match, one of 51 frames with YOLOX-M. No single ID covered 80% of a visit. This coverage diagnostic allows gaps and does not measure event F1. The same six visits lacked matched proposals across every cache. Selection by prior failure prevents general model ranking. Keep the current default and review visibility and localization on the six shared misses.

The replay verifies clip hashes, frame counts, timestamps against 25 Hz and local weight hashes against guard.json. Alternative caches include model hashes. The legacy YOLOX-S cache lacks a model hash, so its checkpoint provenance cannot be independently verified from that file. No fresh inference or speed benchmark was performed.

## Visual review of the six shared misses

Run `python -m scripts.shared_misses13` after visit_compare13. The ignored reports/v13/window13/shared_misses.png pairs an unmarked and XML-marked crop at the first, middle and last annotated frame of each visit. Rows follow the table. The corresponding JSON lists sample indices and peak IoU by checkpoint. Review covered 18 sampled crops. Overlap calculations covered every annotated timestamp in these windows.

| Scene and XML label | Any overlap | IoU at least 0.30 | Peak IoU |
|---|---:|---:|---:|
| Browse1-additional 2 | 23/76 | 8 | 0.4714 |
| Meet_Crowd 0 | 37/51 | 3 | 0.3490 |
| Meet_Crowd 1 | 27/51 | 3 | 0.4834 |
| TwoEnterShop1front 9 | 0/51 | 0 | 0 |
| Walk1-additional 4 | 39/76 | 0 | 0.1033 |
| Walk1-additional 5 | 39/76 | 0 | 0.0913 |

For each annotated person-frame take the maximum IoU across all five proposal caches before one-to-one assignment. Of 381 observations, 165 had positive overlap, 14 reached 0.30 and none reached 0.50. This optimistic diagnostic cannot establish that an overlapping detection represents the same person. Assignment competition cannot explain these zero matches. Even the lower diagnostic threshold gives only sparse support. Keep scoring unchanged.

Browse1 and Walk1 show partial views beside bright foreground structures. The two Walk1 labels cover adjacent areas. Meet_Crowd has low contrast and nearby figures. Several boxes are wider than tall. Image orientation and occlusion complicate using height to estimate distance. The two-pixel-high shop label cannot be verified as a person in the reviewed crops. Keep it in the frozen benchmark pending independent review. These are qualitative observations on selected development frames.

## Visibility review across all 13 development visits

Run `python -m scripts.visit_review13` after visit_support13. Review the ignored reports/v13/window13/visit_sheet_{0,4,8,12}.png files alongside visit_review.json. Each row shows first, middle and last annotated samples in visit_support.json order. Yellow rectangles add three pixels of padding for display only. The script records retrospective visual judgments in REVIEW. These judgments are based on 39 samples with outcomes known. They are neither independent labels nor a trained visibility classifier.

| View | Visits | Original time credits | Single ID on at least 80% of observations | Tracked / annotated person-frames |
|---|---:|---:|---:|---:|
| Overhead lobby | 8 | 1 | 0 | 0/483 |
| Shop front | 2 | 0 | 0 | 0/102 |
| Corridor | 3 | 3 | 3 | 225/228 |

The overhead samples include two visits with overlapping figures, two with low contrast and four against bright foreground features. The shop front shows one partially visible subject near a display and one unresolved annotation. The three corridor figures are distinguishable despite some clipping at the bottom edge. The lone overhead credit is the disputed Meet_WalkSplit event.

All ten visits with median box height under 40 pixels are from the overhead and shop-front views. All three larger visits come from one corridor recording. No boxes have median heights between 27 and 112 pixels exclusive. The 40-pixel grouping follows WINDOWS13.md and cannot establish a minimum usable height. The data cannot isolate camera angle, size, visibility or recording effects. Track coverage is a diagnostic and does not replace event scoring.

For the next evaluation, select independent fixed views containing both smaller and larger subjects within each view. Record visibility before scoring, group simultaneous cameras from the same scene together, and include reviewed negative intervals. Keep the original 13 visits in development only.

## MOT15 within-view size comparison

Two previously unused project recordings were scored at 5 Hz with YOLOX-S, 640 input setting, confidence 0.45, one CPU inference thread and one-to-one IoU >= 0.5. Used valid MOT15 reference rows only. Each observation counts once per sampled frame. Inspected start, middle and end overlays for each video before inference. See DATASET.md for sources and replay.

| View | Frames sampled | Under 40 px | 40 to under 100 px | At least 100 px |
|---|---:|---:|---:|---:|
| KITTI-17 | 73 | 39/72 (54.17%) | 143/147 (97.28%) | 108/123 (87.80%) |
| TUD-Stadtmitte | 36 | No samples | No samples | 196/233 (84.12%) |

KITTI shows a 43.11 percentage point recall gap between small and middle bins within one view. The middle group also exceeded the largest, so size alone does not explain misses. Annotations can extend off-frame. Overlap, truncation and repeated observations of the same pedestrians may affect these results. No causal attribution or minimum usable height is established. The TUD sample cannot measure within-view size differences. These are preview box recall counts only. No event metrics or release decisions follow from them.

## MOT15 trajectory replay

Run `python -m scripts.mot15_review --score` once, then `python -m scripts.mot15_tracks` from the root. The first command stores annotations and proposals locally in reports/v13/mot15/samples.json. Keep this ignored cache private. The second reads it, checks box recall against recall.json and writes continuity.json. The detector rerun reproduced every previously recorded size count.

| Preview | Detection hits | Tracked hits | ID changes | After a gap |
|---|---:|---:|---:|---:|
| KITTI-17 | 290/342 | 272/342 | 30 | 25 |
| TUD-Stadtmitte | 196/233 | 182/233 | 10 | 10 |

Used separate ByteTrack sessions at 5 Hz with activation 0.45, buffer 21, overlap 0.15 and timestamp handling. An ID change means the assigned track differed from the previous matched track for a continuously annotated reference. A gap is one or more annotated samples without an IoU 0.5 track match. Missing reference samples reset history. Gaps can reflect localization errors or absent output. Counts do not distinguish fragmentation from mistaken reassignment and are not official MOT scores.

| KITTI reference | Small samples | Detector misses | Misses with a match using all proposals | Tracked matches |
|---|---:|---:|---:|---:|
| 6 | 17 | 7 | 1 | 10 |
| 7 | 19 | 12 | 5 | 10 |
| 8 | 18 | 6 | 2 | 13 |
| 9 | 18 | 8 | 1 | 8 |

Reference 7 contributed 12 of 33 misses. All four had misses. Rerunning one-to-one assignment on the full proposal pool supplied matches for 9 misses. This does not imply that lowering activation recovers nine tracks. Tracking covered 41/72 small observations versus 39/72 detector hits. Investigate the 35 post-gap changes separately from the five changes between adjacent samples. No independent event labels or deployment claims.

## MOT15 ID changes and event replay

Run `python -m scripts.mot15_switches` after the continuity replay. The local switches.json file records every ID change by clip, reference, sample, gap length and old/new ID. All four settings reuse the same 109 samples. Each replay checks detection counts, and the baseline reproduces both earlier continuity totals.

Of 35 changes following gaps, 20 followed one unmatched sample. In 28 gaps at least one above-threshold detection matched the reference during the gap. Two more gaps had matches only when including all proposals. Five gaps had neither. All five adjacent changes occurred in KITTI while the old ID was still output. Two of the five newly assigned IDs had most recently matched a different reference. These associations warrant review and cannot establish the cause of an ID change.

| Buffer / overlap | Matched track observations / 575 | Unmatched track observations | ID changes | Small matches / 72 | Presence TP / FP / FN | Presence F1 |
|---|---:|---:|---:|---:|---:|---:|
| 21 / 0.15 baseline | 454 | 46 | 40 | 41 | 4 / 8 / 9 | 32.00% |
| 30 / 0.15 | 455 | 47 | 40 | 41 | 4 / 9 / 9 | 30.77% |
| 21 / 0.10 | 458 | 48 | 32 | 39 | 5 / 7 / 8 | 40.00% |
| 30 / 0.10 | 460 | 48 | 34 | 39 | 5 / 7 / 8 | 40.00% |

Each setting reproduced 7 of 11 reference crossings with zero unmatched crossing predictions. Precision was 100%, recall 63.64% and F1 77.78%. Both clips were scored separately before pooling counts. KITTI contributed 5/9 crossings and TUD 2/2. TUD stayed at 3/4 visits with one extra across settings. Only KITTI gained a matched visit at lower overlap. Track observation counts include repeated frames and are distinct from event counts.

Reference events are derived from valid 5 Hz sampled boxes. The center 40% of frame width requires two continuous seconds. Presence matches require the same ID on at least half the reference window and time error at most 0.5 seconds. Midline crossings use successive annotated horizontal centers, retaining the previous side on exact contact and restarting after missing labels. Each prediction must match direction and reference label at emission via IoU assignment, within two samples, one-to-one. Short events between samples may be missed. Settings describe tracker association only. The scoring IoU remains 0.5.

Keep defaults unchanged. The lower overlap result lost small matches, increased unmatched track observations and rests on one extra matched visit. These two development clips lack independently reviewed event intervals. Next check transfer on other development recordings before considering a change.

## Overlap transfer decision

Retain 0.15. Run `python -m scripts.overlap_transfer13` with the five existing MOT17/20 development caches. Results go to reports/v13/holdout/overlap_transfer.json. This is a paired replay of 311 derived two-second presence references in the same 15-second windows, sampled at 5 Hz. Each pair shares inputs and detector counts. Tracker buffer 21, confidence 0.45 and evaluation IoU 0.5 stayed fixed. Sum counts before calculating metrics. Modes reuse references and must not be pooled together.

| Mode | Overlap | Matched | Extra | Missed | Presence F1 | ID changes | Small box matches / 1565 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 0.15 | 46 | 102 | 265 | 20.04% | 454 | 150 |
| Full | 0.10 | 45 | 104 | 266 | 19.57% | 497 | 151 |
| Crop | 0.15 | 56 | 107 | 255 | 23.63% | 484 | 168 |
| Crop | 0.10 | 55 | 109 | 256 | 23.16% | 528 | 169 |

Each cell below shows baseline to candidate. Changes use the previous assigned ID within continuous sampled annotation spans.

| Recording | Full matched | Full ID changes | Crop matched | Crop ID changes |
|---|---|---|---|---|
| MOT17-09 | 1 to 1 | 75 to 72 | 1 to 1 | 75 to 72 |
| MOT20-01 | 9 to 8 | 118 to 125 | 9 to 8 | 131 to 138 |
| MOT20-03 | 20 to 19 | 71 to 77 | 26 to 25 | 78 to 85 |
| MOT20-02 | 4 to 4 | 111 to 113 | 5 to 5 | 116 to 116 |
| MOT20-05 | 12 to 13 | 79 to 110 | 15 to 16 | 84 to 117 |

At 0.15 in crop mode, 210 of 255 missed visits had matched track boxes at fewer than half of the sampled reference timestamps. Another 13 had enough samples across IDs but no single ID met the half-window threshold. The other 32 had enough single-ID support yet did not match a prediction. Full-frame counts were 216, 12 and 37 respectively. These categories describe scoring support, not proven causes. Check raw proposal availability and annotation visibility within sparse visits before attributing them to detection or tracking. No independent release claims.
