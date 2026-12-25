# SENTINEL TEST_REPORT

## Windows clean installation and recovery

An archive of commit 24c7635 installed 59 Python packages with uv and 65 frontend packages with npm from existing local caches. The production build passed. The checkout without local media or weights passed 98 tests with five skips. After applying the recovery changes, six focused storage tests and two Chrome workflows passed in that copy. The launcher served HTTP 200 at / and /api/health with model readiness false and shut down cleanly. This check used Python 3.11 and Node 24 on Windows. Network installation and Linux were not tested.

The working tree with local assets passed 109 backend tests with the two existing warnings. The new tests exercise missing source files, MPEG previews without originals, decoder failure after ingestion, cleanup and retention after recovery from running, paused and stopping states. Test fixtures use temporary storage.

After the README setup steps, run these commands from PowerShell in the repository root.

~~~powershell
uv lock --check
.venv/Scripts/python.exe -m pytest -q backend/tests/test_storage_recovery.py
.venv/Scripts/python.exe -m pytest -q
npm.cmd --prefix frontend test -- --workers=1 --grep "demo to reviewed|version comparison"
~~~

## Dashboard quality pass

103 backend tests passed in 65.60 seconds. Six Playwright tests passed in 1.4 minutes on Chrome with an isolated local database, including a simulated camera, delayed session responses, 390 px layout, saved zones and settings, review actions, local exports and all four synthetic scenarios. The production build, Ruff F/E401 and whitespace checks passed. Warnings remain for the Starlette test client, intentional duplicate timestamps, console color flags and Lucide client directives. This pass did not measure detector accuracy or exercise physical camera hardware.

Run from the repository root in PowerShell with the virtual environment active and the frontend dependencies installed.

~~~powershell
python -m pytest -q
ruff check --select F,E401 backend scripts
git diff --check
Set-Location frontend
npm.cmd run build
npm.cmd test -- --workers=1
~~~

## Additional CAVIAR coverage

All 92 backend tests passed in 46.96 seconds with the existing Starlette and repeated-timestamp warnings. Tests cover size bins, one-to-one matching, empty and incomplete data, fresh trackers, coordinate restoration and validation-set exclusion. The [development report](WINDOWS13.md) records 10 detector settings, two orientation experiments and five event replays. Ruff F/E401 and whitespace checks passed.

## Tracking continuity experiments

The [association report](ASSOCIATION13.md) records the cached development replay, baseline equivalence check and validation results. Five additional tests cover 5 Hz starts, stale samples, crop exclusions and continuity at both native frame rates. The backend suite passed 88 tests with two existing warnings.

## Independent recording check

All 83 backend tests passed in 84.99 seconds. Added coverage for 25 Hz timing, native image width and one-to-one matching. The existing Starlette deprecation and intentional repeated-timestamp warnings remain. Ruff F/E401 and whitespace checks passed. No frontend changes in this phase. The [holdout report](HOLDOUT13.md) records all four modes and the separate 16-alert development audit.

## V1.3 development verification

The full MOT17 visit follow-up passed 56 backend tests in 33.26 seconds and four Chrome workflows in 1.2 minutes. Chrome checked both sampling rows against the local API. Backend tests cover interrupted cache reuse, invalid report counts, simultaneous visits, missing labels, re-entry and an unrelated track reaching the same dwell threshold. The production build, Ruff and whitespace checks passed. Existing Starlette deprecation and Vite directive warnings remain. Run `python -m pytest -q`, `npm.cmd --prefix frontend run build` and `npm.cmd --prefix frontend test` after [generating the two local visit reports](EVALUATION.md#mot17-prolonged-visits).

The MOT17 follow-up ran two 90-frame excerpts on each detector using one inference thread. All 17 targeted tests passed across test_v13.py, test_metrics.py and test_release.py, including coordinate conversion, count pooling and exclusion of development footage. Ruff and whitespace checks passed. The Starlette deprecation warning remains. See [the MOT17 comparison](V1.3_REPORT.md#external-development-check-on-mot17).

The laptop follow-up passed 47 backend tests, including backward-compatible thread settings, invalid thread limits and simultaneous-event coverage. The two-thread CPU smoke test reproduced all observed events and timestamps for both detectors on the same 95 frames. See [the laptop follow-up](V1.3_REPORT.md#laptop-defaults-and-follow-up).

45 backend tests passed in 36.54 seconds on the final run. All four Chrome workflows passed in 1.3 minutes, including the development and validation table check. TypeScript and Vite production build, Ruff F/E401, offline lock and whitespace checks passed. The prior Starlette deprecation and Vite directive warnings remain.

The initial Browse3 experiment rejected a 150-frame request on a 134-frame prefix. Retested all models with 120 frames for each validation recording. All candidate checkpoints passed local digest and still-image checks. See [comparison and reproduction commands](V1.3_REPORT.md). No independent test or training run was attempted.

See the [V1.1 reliability report](RELIABILITY.md) for the current measurements, scope and outstanding checks. Earlier checkpoints below describe the version tested at the time.

Phase 1 OpenCV basketball repeated five frames, 10 boxes, 6.76 processing FPS including encode, excluding model load. Reproduce with python -m pytest -s backend/tests/test_detection.py. No accuracy inference.

## Verification

Checkpoints and cumulative pytest results are in PROGRESS.md. Run from the root with the environment active.

```bash
python -m pytest -q
python -m scripts.evaluate
python -m scripts.export
npm --prefix frontend run build
npm --prefix frontend test
```

- Pytest covers decode and corrupt files, model absence, blank scenes, real sample inference and re-encode, two trackers, brief loss, expiry, resize, overlap, boundaries, dwell, pause, session control, SQLite restart, deletion, masking, evidence and reviews. Optional real inference tests require local assets. A synthetic negative-control test covers the disabled specialist interface.
- Browser test uses a private temporary database, generated footage, a simulated camera and Chrome. It draws a zone, runs, pauses, resumes, reviews, checks charts, uploads, checks width at 390 pixels and saves a camera sequence. The final scenario took 19.7 s and the suite 25.9 s. No physical device tested.
- Earlier failures included a chart union type, a selector matching two buttons and a header-only browser WebM. Fixed by normalizing chart arrays, selecting the review control and encoding timestamped camera frames locally. The test service now shuts down explicitly.
- Build succeeded with a Lucide module directive warning. Pytest emits a Starlette httpx deprecation warning. Playwright reports a color environment warning. The launch smoke returned HTTP 200 from Windows localhost with ready true and objects false.
- See MODEL_COMPARISON.md for the unlabelled two-configuration CPU run. Speed measurements are device-specific.
Final Windows run with both optional assets present — 14 passed, 0 failed, 1 deprecation warning in 17.11 seconds. Browser workflow — 1 passed. No real-world ground truth was evaluated.

## Region editor regression check

Reproduced disabled Save region for an unnamed polygon. Chrome now covers unnamed polygons including clicks at 95% image height, save feedback, reload, rename, line validation, duplicate recovery, deletion, drag-to-draw fence, editor playback, stopped run controls, changed overlays and settings persistence. The second workflow also caught a late upload redirect when another source was already present.

The production build passed. Both Chrome workflows passed in 33.9 s. Backend regression tests passed 14/14 in 22.00 s with the previously documented deprecation warning. Reproduce from the project root with npm.cmd --prefix frontend run build, npm.cmd --prefix frontend test and .venv/Scripts/python -m pytest -q. The running localhost service returned the same asset references as the rebuilt index.

## Version 1.0

The Windows CPU run passed 24 backend tests in 30.74 s. Three Chrome workflows passed in about 1.3 min, including the five-preset workflow in 45.8 s. TypeScript and Vite built successfully. Ruff F and E401 checks and the offline uv lock check passed. The Starlette test-client deprecation warning remains. Tested using temporary storage. Launch checks verified the host served 1.0.0 and reported the object checkpoint and sample available.

| Scenario | Video time observed in the API test |
|---|---|
| Synthetic restricted movement | 0.8 s entry, 7.2 s repeated turns, 12.0 s exit, 13.5 s entry and repeat visit |
| Synthetic border | 3.0 s crossing |
| Synthetic dwell | 1.4 s entry, 3.4 s presence, 5.4 s stationary, 7.9 s exit |
| Simulated fence | 2.4 s entry and 3.8 s exit |
| Santoku repeated still | One pending candidate at 0.0 s, rounded score 0.39 on the encoded frame. Dismissal persisted. |

The same uploaded sample produced no candidate by default and one when explicitly enabled. No candidate appeared on the basketball control. Raw kitchen stills produced different maximum class scores. Santoku scored 0.369 and Chef's knife scored 0.244, a miss at the 0.30 prototype threshold. These development samples informed the exercise and are not held-out validation.

Reproduce in the activated environment with python -m pytest -qs backend/tests/test_scenarios.py backend/tests/test_objects.py, then npm.cmd --prefix frontend run build and npm.cmd --prefix frontend test. Fetch the model and Santoku fixture per README before running. Use the optional basketball sample for the negative control.
## CCTV regression update
See [CCTV testing](CCTV_TESTS.md). The final backend run passed 27 tests with one Starlette deprecation warning. The production frontend built and all three Chrome workflows passed before the final backend-only MPEG source retention change. The real-image knife benchmark failed despite passing workflow tests.
Additional recording run covered 820 frames across seven excerpts. See [CCTV checks](CCTV_TESTS.md). Backend regression suite passed 27 tests in 58.24 s with one Starlette deprecation warning.
See [physical fence and lobby tests](CCTV_TESTS.md#physical-fences-and-additional-lobby-checks) for the seven API runs and their limitations.

## V1.1 final verification

33 backend cases passed in 37.54 seconds with one Starlette TestClient deprecation warning. Three Chrome workflows passed in 1.4 minutes after updating the previous disabled-control expectation to check that experimental controls are absent. Production TypeScript and Vite build passed with lucide-react module directive warnings. Ruff F and E401 checks, Git whitespace and offline uv lock checks passed. No failing automated cases remain. Tests used isolated databases, including a version 1 fixture. See [the measured limitations](RELIABILITY.md) before interpreting these results.

## V1.3 tracking and prolonged presence

After the 51-miss audit, `python -m pytest -q` passed 63 tests in 175.82 seconds with the existing Starlette warning. New checks cover clipped feet, ambiguous corners, concave regions, overlap assignment, miss categories and ID recovery versus expiry. The cached MOT17 and CAVIAR replays completed. See [results and regressions](V1.3_REPORT.md#audit-of-51-missed-visits). No frontend changes or new browser run in this iteration.

The full backend suite passed 59 tests in 33.82 seconds with one Starlette TestClient deprecation warning. All four Chrome workflows passed, including the updated benchmark comparison. The production build passed with lucide-react directive warnings. Ruff F/E401 and Git whitespace checks passed.

Repeat with `python -m pytest -q`, `npm.cmd --prefix frontend run build` and `npm.cmd --prefix frontend test`. The regression tests cover sparse visits, repeated timestamps, short occlusions, expiry, weak box associations and persisted evidence explanations. For the separate cached recording comparisons see [evaluation commands](EVALUATION.md#tracking-and-dwell-comparison) and [measured results](V1.3_REPORT.md). Passing software tests does not establish the 70% event quality target.

## V1.2 verification

39 backend tests passed in 42.15 s. Four Chrome workflows passed in 1.4 minutes. The build, Ruff F/E401 and offline lock checks passed. Starlette reported a TestClient deprecation warning. Vite reported ignored lucide-react client directives. Variable-rate metadata initially reported 0.393 s for a final frame at 0.600 s. The added guard suppresses the estimate for this inconsistent header. Video timestamps remain authoritative. See [release report](V1.2_REPORT.md).

## V1.3 small-person modes

The full backend suite passed 67 tests in 47.56 seconds with the existing Starlette warning. The four focus tests also passed after the final 5% rectangle rounding fix. They exercise clipping, duplicate handling, crop rate limits, adaptive activation, raw score preservation, defaults, invalid regions and a local YOLOX image smoke test. Production TypeScript and Vite build passed with existing lucide-react warnings. All four Playwright workflows passed with one worker in 1.3 minutes, including saving the combined mode, reloading the rectangle and switching off. Ruff F/E401 and Git whitespace checks passed.

Run `python -m pytest -q`, `npm.cmd --prefix frontend run build` and `npm.cmd --prefix frontend test -- --workers=1`. The separate [MOT17 replay](EVALUATION.md#small-person-comparison) found more small boxes and lower visit F1. No live camera or independent validation was used.

## V1.3 tracking and detection fusion

The subsequent occlusion audit passed all 76 backend tests in 61.44 seconds, including four new tests for current-frame evidence, repeated timestamps, near-edge jitter and simultaneous unmatched alerts. Warnings were the existing Starlette deprecation and an expected duplicate timestamp in the tracker regression test. Ruff F/E401 and whitespace checks passed. Run `python -m pytest -q` and the [cached comparisons](EVALUATION.md#occlusion-audit). The CSV was checked for 47 misses and 28 extras. No frontend changes or browser rerun in this iteration.

All 72 backend tests passed in 99.42 seconds with the existing Starlette TestClient deprecation warning. Five new cases cover preservation of active IDs, ambiguous matches, resolution changes, timestamp-based confirmation at two rates, gap expiry and preview-only proposals. The targeted focus and fusion suite passed all nine cases. Production TypeScript and Vite build succeeded. Four browser workflows passed with one worker in 1.3 minutes. Ruff F/E401 and Git whitespace checks passed.

Run `python -m pytest -q`, `npm.cmd --prefix frontend run build` and `npm.cmd --prefix frontend test -- --workers=1`. The [four-mode comparison](V1.3_REPORT.md#tracking-and-detection-fusion) used the same cached full and cropped detections at 30 and 5 Hz. See [commands](EVALUATION.md#small-person-comparison). Small-box proposal scores stayed unchanged in all eight replay comparisons. The event and tracking tradeoffs are reported separately.

## V1.3 motion recovery, perspective and timing

The full backend suite passed 81 tests in 52.94 seconds. The 21 targeted tests passed again after the short-duration timing adjustment. Warnings were the existing Starlette deprecation and the expected duplicate timestamp in the regression fixture. Ruff F/E401 and Git whitespace checks passed. No frontend files changed in this iteration. Run `python -m pytest -q` and the [cached comparison commands](EVALUATION.md#stability-comparison).

All five 30 Hz comparisons matched the same 22 reference visits. The timing regression check with CAVIAR kept 16 development matches and eight extras, with mean absolute timing error falling from 80 to 70 ms. Same-site validation remained at two matches, zero extras and 40 ms. To repeat, pass timing=True and edge_support=True in the CAVIAR score call in EVALUATION.md. This checks start timing only. The new perspective and recovery measurements are from MOT17.

## Zone transition audit

All 95 backend tests passed in 77.73 seconds with two existing warnings. The [audit](ZONE_AUDIT13.md) includes the original and rotated event traces, paired five-model replays, MOT consistency checks and reproduction commands. Tests cover width ambiguity, genuine translation, expiry, fence behaviour and API settings persistence.

## Two additional MOT20 recordings and evidence checks

The [follow-up report](FOLLOWUP13.md) records the one-thread worker benchmark and separate annotation and video runs. All 98 tests passed in 84.45 seconds with the same two warnings. New coverage checks consecutive source frames, one-to-one association by label, direction and time, and unsupported timing matches. Both worker runs verified pending snapshots, complete annotated output and temporary data cleanup.

## Evidence review and full station benchmark

All 102 backend tests passed in 96.88 seconds with the two existing warnings. New tests cover containment versus overlap, disjoint boxes, sensitivity denominators and sampling intervals. The [diagnostic report](DIAGNOSTICS13.md) includes the full 429-frame worker verification, timing and memory measurements, and the two disputed matches.

## Region recovery and dependency review

Windows local run. Fresh locked Python environment with imageio_ffmpeg absent, numerical library thread limits set to one. 109 passed in 57.95 seconds. Warnings concerned the Starlette test client and an intentional repeated timestamp. Frontend production build passed with lucide-react directive warnings. Playwright passed 7 of 7 in 1.5 minutes using the usual local server setup. The new scenario injected HTTP 503 and verified draft retention, retry and keyboard polygon saving. No real footage accuracy measurements in this run.

From the root in PowerShell

    uv run --locked python -m pytest -q
    uv run --locked python scripts/licenses.py
    Set-Location frontend
    npm.cmd run build
    npm.cmd test -- --workers=1

## V1.3 association audit
Run `python -m pytest -q` from the project root. 110 passed in 52.38 seconds with the existing Starlette and repeated timestamp warnings. The new regression covers simultaneous alerts, label zero, window bounds and inconsistent replay data. Ruff passed on both new files. Run `python -m scripts.support_audit13` with cached guard and residual reports to reproduce the two flags in DIAGNOSTICS13.md.

## CAVIAR visit support
Run `python -m scripts.visit_support13` to reproduce 13 reference windows from the development cache. Run `python -m pytest -q` for the full suite. 115 passed in 50 seconds with two existing warnings. Five new cases cover proposal and activation gaps, missing tracks, ID zero, multiple IDs and empty input. Ruff passed on both new files.
Checkpoint replay passed for five caches and 13 reference windows per model. See DIAGNOSTICS13.md for reproduction. python -m pytest -q passed 117 tests in 57.86 seconds with two existing warnings. New tests check timestamp drift, checkpoint mismatch and separate ID coverage. Ruff passed on the three affected Python files.
Shared miss audit reproduced six windows with python -m scripts.shared_misses13. Inspected 18 sampled crops. python -m pytest -q passed 119 tests in 42.15 seconds with two existing warnings. Ruff passed for the new script and tests. Generated frame crops are Git-ignored.
Visibility review reproduced 13 visits with python -m scripts.visit_review13. Inspected 39 samples. python -m pytest -q passed 120 tests in 55.37 seconds with two existing warnings. Ruff passed on both new files. Regression checks separate time credits from support, test the 40-pixel boundary and reject missing or repeated visits.
MOT15 replay passed on both previews, 109 sampled frames and 575 valid annotated boxes. See DATASET.md for commands and DIAGNOSTICS13.md for results. python -m pytest -q passed 125 tests in 63.36 seconds with two existing warnings. Five new tests cover coordinate conversion, ignored rows and size boundaries. Ruff passed for both new files.
MOT15 continuity replay reproduced previous size counts. Full python -m pytest -q run passed 127 tests in 50.52 seconds with two existing warnings. After adding the post-gap breakdown, both focused tests passed via python -m pytest -q backend/tests/test_mot15_tracks.py and both recordings replayed successfully. Ruff passed. See DIAGNOSTICS13.md for replay commands.
MOT15 paired comparison reproduced 40 baseline changes and completed all eight clip/configuration runs via python -m scripts.mot15_switches. New tests cover reassignment, gaps, exact line contact and one-to-one directional scoring. python -m pytest -q passed 130 tests in 56.51 seconds with two existing warnings. Ruff passed on all three affected Python files.
Overlap transfer replay completed 20 cached runs via python -m scripts.overlap_transfer13. All 133 tests passed in 41.56 seconds with two existing warnings using python -m pytest -q. Three new tests cover sampled gaps, count pooling and visit support categories. Ruff passed on both new files.

Verification completed locally. The full backend suite passed 140 tests in 80.05 seconds with two existing warnings. After extending MOT15 isolation, 17 focused tests passed with one warning. The frontend production build passed with lucide-react directive warnings. All seven browser tests passed using one worker in 1.5 minutes. The closure replay accounted for 311 visits. No independent final score was produced.

## V1.3 submission check on Windows

A separate checkout of the tracked project plus the pending dashboard changes was installed with locked Python and npm dependencies. It had no local recordings, model weights or saved benchmark results. The synthetic dashboard and production build worked. Pytest reported 135 passed, 5 optional asset checks skipped and 2 warnings. The production build emitted dependency directive warnings. All 7 Playwright workflows passed in Chrome after correcting navigation from the feed to recording-specific history. The preset test covers re-entry, separate fence observations and opening the selected exit in a grouped timeline. See [README](../README.md) for commands. The earlier 140-test result used local assets.
