# SENTINEL EVALUATION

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
