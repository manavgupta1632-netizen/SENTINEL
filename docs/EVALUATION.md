# SENTINEL EVALUATION

The [independent recording check](HOLDOUT13.md) covers three real fixed-camera windows and the original 16 late alerts. Keep these recordings separate from development data.

## MOT17 prolonged visits

### Stability comparison

Use the local MOT17 labels and prior full and crop caches. Run sequentially from the project root.

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
python -m scripts.stability13
python -m scripts.focus13 --refined
python -m scripts.focus13 --refined --step 1
~~~

The first command runs previous, occlusion-only, perspective-only, timing-only and combined selective crop comparisons at 30 Hz. To repeat one, append baseline, occlusion, perspective, timing or combined. Inspect reports/v13/mot17/stability-*.json for visit-level matches, timing and visibility. The other two commands produce focus-refined-6.json and focus-refined-1.json. Compare to the corresponding focus-temporal files from the preceding iteration. No inference or training is required once the caches exist. See [comparison](V1.3_REPORT.md#occlusion-perspective-and-timing-comparison).

### Occlusion audit

Use the local caches described below. Run sequentially with one OpenBLAS and OpenMP thread.

~~~powershell
python -m scripts.occlusion13 --prior
python -m scripts.occlusion13
python -m scripts.occlusion13 --export
python -m scripts.focus13 --temporal
python -m scripts.focus13 --temporal --step 1
~~~

The first three commands write audit-crop.json, audit-temporal.json and visit-audit.csv under reports/v13/mot17. The CSV contains the prior 47 misses and 28 extras. Frames are zero-based and times are video seconds. Offsets are alert frame minus reference frame. For misses, support counts use the reference window. For extras, they use the alert window and the dominant matched label. Revised matching is reported for reference visits only because tracker IDs can change between runs. One-to-one assignment records exact unused indices, including simultaneous alerts.

The final commands run all four current modes at 5 and 30 Hz. The earlier --stable commands below reproduce the preceding release. For the independent check of the rule change on existing CAVIAR caches, run the following in Python.

~~~python
from scripts.compare13 import inputs, score
rows = inputs()
for edge in (False, True):
    result = score(rows, "yolox", buffer=21, overlap=.15, coverage=.8, edge_support=edge)
    print(result["development"]["metrics"], result["validation"]["metrics"])
~~~

### Small-person comparison

With the existing full-frame YOLOX caches, MOT17 videos and labels, run the following sequentially from the repository root. The first command runs local CPU inference for missing crop caches and timing probes. The other commands replay cached boxes. The optional initial runs reproduce the less restrictive development experiment.

~~~powershell
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
python -m scripts.focus_cache13
python -m scripts.focus13
python -m scripts.focus13 --step 1
python -m scripts.focus13 --stable
python -m scripts.focus13 --stable --step 1
python -m scripts.focus13 --initial
python -m scripts.focus13 --initial --step 1
~~~

See [results and definitions](V1.3_REPORT.md#small-and-distant-people). Local JSON reports are under `reports/v13/mot17/focus-guarded-{1,6}.json`. The suffix is the sampling stride. The initial versions use `focus-results-{1,6}.json`. Each includes per-scene outcomes, pooled counts and mean model timings. The 5 Hz sampling option belongs to this replay, not to dashboard playback controls.

The two commands with `--stable` produce `reports/v13/mot17/focus-stable-{1,6}.json`. Plain focus13 runs reproduce the previous fusion strategy. Compare [all four modes](V1.3_REPORT.md#tracking-and-detection-fusion). The small-box metric includes proposals before tracking. The tracked metric counts only assigned boxes. The recovered count is for single-frame gap fills and confirmed counts qualifying crop observations. Neither counter measures distinct visits.

### Tracking and dwell comparison

After generating the full-frame caches below, run these commands sequentially. The publish command writes only to local ignored reports. It sends nothing outside the laptop.

~~~powershell
python -m scripts.continuity13 02
python -m scripts.continuity13 04
python -m scripts.continuity13 publish
python -m scripts.misses13
python -m scripts.continuity13 caviar
~~~

For the current comparison alone, run `python -m scripts.misses13` on the existing full caches. The preceding three commands reproduce the historical experiment and replace the dashboard files with historical results. Run misses13 last for MOT17. It writes the current comparison and a local per-visit audit at `reports/v13/mot17/misses.json`. Each row records the original outcome, revised match, reference frame, support counts and candidate alert offsets in frames. An offset of +16 is already too late at 30 Hz. Counts of raw detections are optimistic because overlapping references may share a box. The tracked count requires one-to-one matching. The breakdown identifies the earliest failed check and cannot establish a unique physical cause.

The two MOT17 scenes run with each combination of 0.10 and 0.15 tracking overlap and 0% and 80% visit coverage. The tracker uses bounding box intersection over union for association. Evaluation still requires IoU of at least 0.5 to assign a predicted box to a label. A switch means a labelled person matched a different temporary ID from the previous successful match in that recording, including matches after gaps. The dwell coverage check uses observed in-zone timestamps divided by all processed timestamps from the first confirmed in-zone position, including missing frames. It uses two counters per active region visit. Counting distinct timestamps avoids counting pauses and multiple people as extra frames.

The API prefers updated-full-visits.json and updated-long-visits.json when available. The original reports remain available for comparison. The CAVIAR command requires the earlier development caches. It produces reports/v13/continuity-caviar.json and leaves the historical Model Evaluation detector grid intact.

### Original replay outputs

Use the [MOT17 inputs](DATASET.md) and the original YOLOX-S model. Run these sequentially from the activated project environment.

~~~powershell
python -m scripts.mot_long13
python -m scripts.mot_long13 --full
~~~

The first run samples 5 frames per second throughout both recordings. The second fills the gaps up to 30 frames per second and writes a checkpoint every 150 frames. Rerun the command after an interruption. The earlier 90-frame predictions, when available, are reused after checksum and alignment checks. No training takes place. Reports are written under reports/v13/mot17 as long-visits.json and full-visits.json. GET /api/benchmarks/visits returns pooled counts only.

Reference visits use all annotated frames, independent of detector sampling. Require the horizontal box center strictly between 30% and 70% of image width for two continuous seconds (61 frames including both endpoints). Missing labels and exits break continuity. Count one event per continuous visit. This arithmetic check is separate from the application rule, which tolerates short gaps and near-edge noise. A disagreement can reflect these definitions.

For each sampled frame, associate predicted and labelled boxes one-to-one at intersection over union of 0.5 or greater. Match events one-to-one within 0.5 seconds of the reference time. For the stricter score the same temporary track must match the labelled box on at least half of the samples within the two-second reference interval. The time-only count omits this overlap condition. Both checks operate within individual recordings. The full 55-second check overlaps the earlier short trial, so never pool their totals. Nothing here substitutes for human-reviewed event labels.

## V1.3 independent test

Use the JSON schema below. Give each row an explicit recording group and every test row an `independent_human_labels` boolean set to true only after independent review. Use unseen local videos under datasets/independent/. Include regions, durations, exhaustive event lists and at least one reviewed negative clip with an empty list. Keep related takes together. Use the same zone names and event kinds as the dashboard API. A human must verify independence, adequate coverage, authorization and label accuracy. The software cannot detect relabelled edits of the same source.

Freeze a single model and confidence using development and validation data first. Run `python -m scripts.final13 datasets/manifest.json --model yolo11s --confidence 0.45` only if this example is your frozen choice. It refuses to overwrite reports/v13/final.json. A pass requires event precision, recall and F1 each at least 0.70 before rounding. An unsupported or undefined result cannot pass. Do not tune against these results. The older two-resolution experiment is for development only.

The historical V1.2 results stay in reports/v12. New `scripts.release` worker replays write to reports/v13/worker. See [the development report](V1.3_REPORT.md) for the current detector comparison and exact commands.

See the [V1.1 reliability report](RELIABILITY.md) for the current measurements, scope and outstanding checks. Earlier checkpoints below describe the version tested at the time.

## Movement baseline

Use up to 120 bottom-center samples within 1.5 seconds in each restricted zone. Visual trails remain limited to 48 samples. Require five samples, no adjacent gap above 0.5 seconds, two legs each at least 0.2 s and 0.08 normalized units, with cosine below −0.8. Suppress repeat turns for 3 seconds. Run python -m pytest backend/tests/test_movement.py for the straight, stationary and turn fixtures. A turn can reflect ordinary walking, camera motion, jitter or an association error.

experiments/anomaly.py fits per-feature means and variances using reference tracks only. Features are mean normalized speed, speed variability and displacement divided by path length. Squared standardized distance is for offline comparison only. Perspective and frame sampling affect the score. There is no deployed threshold or interpretation of intent.

## Labelled comparisons

The JSON manifest is a list. This is a schema example only.

```json
[{"scene":"lab-01","split":"test","path":"datasets/lab-01.mp4","duration":12.4,
"zones":[{"name":"Gate","kind":"line","points":[[0.5,0.1],[0.5,0.9]]}],
"boxes":[{"frame":0,"xyxy":[25,45,100,220],"track":1}],
"events":[{"time":4.25,"zone":"Gate","kind":"crossing"}]}]
```

Use one recording per independent scene with unique IDs. Group repeated takes before creating the manifest. Use train and validation scenes to choose parameters, freeze the two configurations, then run once on test. Only test entries are processed. Paths are relative to project root. Frame numbers begin at zero. Boxes are in source pixels. Annotate every frame including empty ones. Track numbers are arbitrary local annotation IDs. Times are presentation seconds relative to first frame. Event kinds must match emitted strings. Omit unlabelled fields. Empty lists mean verified absence. The script skips a metric family unless every test item supplies its labels.

Run `python -m scripts.evaluate datasets/manifest.json` in the environment. The command writes reports/comparison.json and saves the aggregate in Model Evaluation. Do not mix mock sequences with the held-out set.

- Person TP/FP/FN use confidence-ranked, one-to-one matches within frame and class at IoU ≥ 0.5. mAP averages 101-point interpolated precision over IoU 0.50 to 0.95 by 0.05 at the operating confidence floor. This is a local metric without COCO crowd handling. ID switches count changed matched IDs for the same annotated track, including after gaps.
- Match events one-to-one by scene, kind and region within 0.5 seconds using minimum time error. Overlapping people at the same time can be ambiguous. Extra predictions inside a truth window count as duplicate candidates. Report mean absolute matched timing error and FP divided by annotated hours. Undefined ratios are null.
- For independent object studies pass class-labelled tuples to box_metrics and use experiments.objects.confusion for negative images. Do not combine those scores with person metrics.

## V1.2 development replay

The release test uses the V1.0 frozen report in reports/reliability/baseline.json, the cached V1.1 comparison in reports/reliability/v11-yolox-0.45-result.json and corresponding local videos under datasets/cctv/extra. Preserve these inputs. They are excluded from Git. See RELIABILITY.md for the earlier evidence and CCTV_TESTS.md for attribution. A fresh installation without them still supports ordinary analysis, guided scenarios and imported test manifests.

Run these commands in the activated environment from the repository root.

~~~powershell
python -m scripts.release
python -m scripts.release --resume
python -m pytest -q backend/tests
npm.cmd --prefix frontend run build
$env:SENTINEL_EXPORT='1'
npm.cmd --prefix frontend test -- --grep "version comparison"
~~~

The first command runs all nine clips. The second is an alternative for an interrupted run and reuses existing measurements with matching clip and model hashes and configuration. Always start fresh after logic changes. The report under reports/v12 includes comparison.json, versions.csv, cases.csv and runs.csv. The optional browser check prints all cases to SENTINEL-evaluation.pdf when the comparison is present. The interactive print button respects the current filters.

For independent evaluation, add a group string to each manifest row shared by all recordings of the same scene, camera or related take. The default is the scene ID. The validator checks group overlap, repeated file contents, duplicate scene IDs, timing bounds, known zone names and basic box dimensions. It cannot detect a re-encoded copy with misleading group metadata. Verify the permission, source, labels and group assignments before testing. A split named test alone cannot prove independence. Standalone evaluation now passes video presentation timestamps to ByteTrack.
