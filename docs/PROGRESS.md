# SENTINEL PROGRESS

## V1.3.1 dashboard quality pass

- [x] Checked region persistence, live controls, synthetic scenarios, upload, fake-camera capture, review, settings, analytics and report downloads in Chrome.
- [x] Fixed stopped frame timing, overlapping refresh requests and timestamp rounding. Added progress percentage, process metrics and the opt-in zone width switch.
- [x] Published the [evaluation summary](V13_SUMMARY.md) and added the local density comparison and CSV download under Model Evaluation.
- [x] Verified a fresh Windows build from the lockfiles using cached packages. Tested missing and damaged media, interrupted sessions and retention in isolated databases.
- [ ] Physical camera verification, Linux setup checks and independent release evaluation remain outstanding.

## V1.3 · Local accuracy work

- [x] [Further evaluation](FOLLOWUP13.md) on MOT20-02 and MOT20-05, nine-clip evidence audit and two full worker benchmarks. No settings promoted.
- [x] [Review of both disputed matches, five-scene density comparison and 429-frame benchmark](DIAGNOSTICS13.md). One unsupported presence and one plausible crossing. Original benchmark retained.
- [ ] Obtain independently authored positive and negative event labels before release scoring. See DATA-01.

- [x] [Five-detector comparison, orientation check and core event regression](WINDOWS13.md). Retained existing runtime defaults.
- [x] [Zone transition audit](ZONE_AUDIT13.md) traced four missed entries and five extra alerts. Tested clockwise rotation on three additional windows and added an opt-in zone width check.
- [ ] Verify real crossings with changing box widths on fresh independently annotated clips. Three Hall entries remain missed after rotation.

- [x] [Tracking and timing comparison](ASSOCIATION13.md) across 13 development settings and one validation candidate. Audited 94 missed visits and 284 switches. Kept live defaults because the candidate produced 290 switches.

- [x] [Independent evaluation and timing audit](HOLDOUT13.md) on three fresh recordings. Crop matched 36 of 130 visits. Verified all 16 timing-related extras against the original annotations and spot-checked video frames.
- [ ] Improve early support and reduce fragmented IDs on development scenes. Preserve the three held-out sequences for evaluation only. Human-authored event labels and longer independent evaluation are still outstanding.

- [x] [Compare gap recovery, local scale and start timing](V1.3_REPORT.md#occlusion-perspective-and-timing-comparison) separately and together. Matched timing improved to 115.2 ms. Crop mode still has 46 missed visits and 27 extras. The standard mode remains the default.
- [x] Investigate all 16 extras outside the timing window using published trajectory labels and visual spot checks. Compare scale estimates and false proposals on additional fixed scenes.

- [x] [Audit 47 misses and 28 extras](V1.3_REPORT.md#occlusion-and-visit-audit), add current-frame corroboration and test sustained inside-edge positions. Crop mode now matches 22 of 68 with 27 extras at 30 Hz. Replayed four modes at both rates.
- [ ] Improve assignment of partially visible detections to tracks. Of 46 remaining misses, 29 lack enough overlapping proposals. Check on independently labelled footage before generalizing.

- [x] Compare selective cropping, adaptive confidence and both at 30 and 5 Hz. [Small-box recall improved](V1.3_REPORT.md#small-and-distant-people) but visit F1 fell. Keep modes optional in Settings.
- [x] Separate unassigned detections from active tracks and retest all four modes at both rates. The [fusion comparison](V1.3_REPORT.md#tracking-and-detection-fusion) records the remaining low-rate tradeoff.
- [ ] Validate on separate fixed-camera recordings. Check tentative boxes in crowded scenes and investigate early visits at low sampling rates.

- [x] Audit all 51 misses, handle clipped boxes on bottom-aligned zones and compare 0.5 and 0.7 second lost-track buffers. The 30 Hz replay now matches 20 of 68 visits, with 28 extra alerts and 119 ID switches. See [audit and tradeoffs](V1.3_REPORT.md#audit-of-51-missed-visits).
- [ ] Prioritize the 31 visits with inadequate raw detector overlap. Compare small-person coverage on short local development windows before considering more expensive inference. Monitor extra stationary alerts and ID switches at low sampling rates.

- [x] Test tracking overlap and observed dwell coverage with cached full and sampled MOT17 predictions. Add before-and-after counts to Model Evaluation. The full-frame replay removed four extra visits and eight switches, with 51 missed visits still outstanding.

- [x] Evaluate 68 prolonged visits on the full 55 seconds of MOT17 at 5 and 30 Hz. Display time-only and overlap-supported matches separately in Model Evaluation. Full-frame F1 was 28.57% for this specific task. See [results](V1.3_REPORT.md#full-mot17-prolonged-visits).

- [x] Test both detectors at 0.45 on two MOT17 windows. Keep the original default. Exclude the development recordings from independent tests.

- [x] Audit 19 cached configurations and record box heights for 16 common misses. Custom training deferred pending clearer evaluation data.
- [x] Add low-load laptop defaults and check both detectors sequentially on the same 95 frames.

- [x] Audit all 31 unmatched observations and references against the frozen V1.2 replay.
- [x] Separate detector and tracked box scores. Add three same-site validation windows.
- [x] Add local ONNX comparisons, confidence trials, tracker buffer trials and a dashboard table.
- [x] Test weak fence transitions and keep original session-local tracking and saved settings.
- [x] Add a one-configuration independent test command. See [V1.3](V1.3_REPORT.md).
- [ ] Obtain independently annotated positive and negative recordings. DATA-01 remains open.
- [ ] Reach 70% each for independent event precision, recall and F1. No candidate approved yet.
- [ ] Revisit V1.4 research only after V1.3. No firearm model was added.

## V1.2 implementation checklist

- [x] Verify nine frozen inputs and split isolation. Align standalone evaluation with video time.
- [x] Share event matching between summary and 47 review rows. Test misses, extras, duplicates and empty cases.
- [x] Benchmark the full worker on 1,120 frames. Check all outputs and deletion in isolated databases.
- [x] Implement model comparison, source inspection, performance display and local CSV / printable PDF.
- [x] Add progress, cautious ETA, interruption guidance, storage and missing-evidence messaging.
- [x] Exercise a generated ten-minute recording, variable clocks, interrupted restart and stale media.
- [x] Document results and regression tests. See [release report](V1.2_REPORT.md).
- [ ] Independently labelled new-site evaluation and sustained real inference remain outstanding. See DATA-01.
- [ ] Formal submission formatting, recorded presentation and external publishing remain separate.


See the [V1.1 reliability report](RELIABILITY.md) for the current measurements, scope and outstanding checks. Earlier checkpoints below describe the version tested at the time.

- [x] Environment
- [x] Detection
- [x] Tracking
- [x] Geometry
- [x] Timing
- [x] Persistence
- [x] API
- [x] Dashboard
- [x] Movement
- [x] Experimental objects
- [x] Evaluation
- [x] Delivery

## PHASE COMPLETED · 0 · Environment

- Features implemented — Isolated CPU environment, generated and decoded 100 frames, corrupt input rejection
- Files created or modified — Scaffold, locks, settings, video.py, scripts, docs and backend/tests
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 1 passed in 6.52s
- Tests failed — 0 at checkpoint
- Known limitations — Windows tested only
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 0` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Detection

## PHASE COMPLETED · 1 · Detection

- Features implemented — YOLOX CPU person inference, boxes and timed output
- Files created or modified — vision/detection.py, services/output.py, test_detection.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 3 passed in 12.47s
- Tests failed — 0 at checkpoint
- Known limitations — Fixed tensor 640, no ground truth
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 1` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Tracking

## PHASE COMPLETED · 2 · Tracking

- Features implemented — ByteTrack per session, two simultaneous tracks, normalized coordinates and bounded trails
- Files created or modified — vision/tracking.py and test_tracks.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 4 passed in 12.42s
- Tests failed — 0 at checkpoint
- Known limitations — IDs can switch after overlap or loss. Numeric IDs are scoped to a session.
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 2` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Geometry

## PHASE COMPLETED · 3 · Geometry

- Features implemented — Normalized validated zone models, serialization, finite crossings, overlap and hysteresis
- Files created or modified — schemas/zone.py, rules/geometry.py, rules/engine.py, test_rules.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 6 passed in 14.74s
- Tests failed — 0 at checkpoint
- Known limitations — CRUD persistence integrated in phases 5–7. Initial occupancy does not imply entry.
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 3` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Timing

## PHASE COMPLETED · 4 · Timing

- Features implemented — Dwell observations once per visit using presentation timestamps, pause, re-entry and track loss tests
- Files created or modified — rules/engine.py and test_rules.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 7 passed in 11.22s
- Tests failed — 0 at checkpoint
- Known limitations — Observation gaps up to one second count as continuity
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 4` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Persistence

## PHASE COMPLETED · 5 · Persistence

- Features implemented — SQLAlchemy SQLite migration, transactional snapshots and clips, reviews, interruption recovery, deletion and retention
- Files created or modified — database/store.py, services/evidence.py, test_db.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 8 passed in 13.32s
- Tests failed — 0 at checkpoint
- Known limitations — Retention applies to entire source and derived records. Clips sampled at about 5 Hz.
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 5` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — API

## PHASE COMPLETED · 6 · API

- Features implemented — Local API, session control, media and review endpoints, analytics, thread worker
- Files created or modified — api/main.py, services/analysis.py and analytics.py, test_api.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 9 passed, 1 warning in 16.95s
- Tests failed — 0 at checkpoint
- Known limitations — One active job. HTTP polling avoids socket infrastructure.
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 6` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Dashboard

## PHASE COMPLETED · 7 · Dashboard

- Features implemented — six pages, editor, playback, local camera recording, review, charts and configuration.
- Files created or modified — frontend, scripts/webtest.py, services/video.py, api/main.py, USER_MANUAL.md
- Tests executed — production TypeScript build, Chrome workflow, cumulative pytest.
- Tests passed — 1 Playwright and 9 backend tests.
- Tests failed — 0 on rerun. Corrected chart typing, ambiguous selector and empty WebM capture.
- Measured results — 20.9 s for browser scenario, 16.87 s for pytest.
- Known limitations — camera tested with a simulated stream. Chrome required for this browser test.
- Manual actions required — none for demo.
- How to run and verify — npm run build and npm test in frontend after backend setup.
- Next phase — Movement

## PHASE COMPLETED · 8 · Movement

- Features implemented — Direction reversal baseline, cooldown and separate offline reference distance experiment
- Files created or modified — rules/movement.py, services/analysis.py, experiments/anomaly.py, test_movement.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 10 passed, 1 warning in 16.94s
- Tests failed — 0 at checkpoint
- Known limitations — Perspective, ID switches or camera motion can mimic a turn
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 8` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Experimental objects

## PHASE COMPLETED · 9 · Experimental objects

- Features implemented — Disabled research manifest, pending-only candidate interface and ordinary-object negative controls
- Files created or modified — configs/objects.json, experiments/objects.py, test_objects.py, Settings
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 11 passed, 1 warning in 15.65s
- Tests failed — 0 at checkpoint
- Known limitations — No specialist inference or validated object scores
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 9` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Evaluation

## PHASE COMPLETED · 10 · Evaluation

- Features implemented — IoU AP, event matching, runtime and split checks. CPU comparison 5.17 and 6.10 FPS on one repeated image
- Files created or modified — services/evaluation.py, scripts/evaluate.py, tests, reports/smoke.json
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 13 passed, 1 warning in 16.89s
- Tests failed — 0 at checkpoint
- Known limitations — No labelled held-out material. Runtime only.
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 10` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Delivery

## PHASE COMPLETED · 11 · Delivery

- Features implemented — Startup command, documentation, privacy exclusions, aggregate export and localhost smoke
- Files created or modified — README.md, docs, start.cmd, start.py, scripts/export.py, test_export.py
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — 14 passed, 1 warning in 17.11s
- Tests failed — 0 at checkpoint
- Known limitations — Windows verified. See KNOWN_LIMITATIONS.md and MANUAL_TASKS.md for research inputs.
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py 11` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — Maintenance
- [x] Post-delivery repair — automatic region names, inline validation, full-frame drawing, playback controls, current region preview and stable recording selection. Production build, two Chrome workflows and 14 backend tests passed. See TEST_REPORT.md.

## Version 1.0 prototype

- [x] Restricted movement, repeat visits and stationary intervals scoped to each polygon
- [x] Virtual boundary crossing with direction
- [x] Configurable prolonged presence with distinct stationary observations
- [x] Simulated fence-strip entry and exit
- [x] Optional frame-level COCO knife review, isolated from track IDs
- [x] Five guided scenarios and regression tests
- [ ] Broader specialist object classes remain outside this prototype. See OBJ-01 in MANUAL_TASKS.md.

### PHASE COMPLETED · Version 1.0

- Features implemented — scenario presets, per-zone movement rules, separate object review and controlled upload opt-in.
- Files created or modified — rules/patterns.py, rules/engine.py, vision/objects.py, vision/detection.py, services, settings, API, store, React dashboard, tests, evaluation, export, sample script and documentation.
- Tests executed — rule fixtures, full API, actual CPU inference, Chrome workflows and localhost launch.
- Tests passed — 24 backend and 3 browser workflows. TypeScript build, Ruff checks and offline lock validation passed.
- Tests failed — 0 on final runs. Corrected an import indentation error during development.
- Measured results — see TEST_REPORT.md for event times, model limitations and runtime.
- Known limitations — synthetic motion, simulated fence occupancy and a general kitchen-object class. No person-to-object attribution.
- Manual actions required — none for all five demos. OBJ-01 applies to broader specialist classes.
- How to run and verify — start.cmd and docs/DEMONSTRATION.md
- Next phase — optional held-out evaluation when annotations are available. Advanced features deferred.
- [x] Real CCTV development checks, MPEG playback and original frame analysis, ByteTrack second-stage matching and timestamp fallback. See CCTV_TESTS.md.
- [ ] Continuous positive knife CCTV test remains unavailable. Current model missed all 19 DaSCI examples.
- [x] Additional six CAVIAR views and OpenCV playback test. See CCTV_TESTS.md for missed and unmatched events.
- [x] Three physical fence demos, original MOV comparison and three additional lobby excerpts tested. Repeated fence alerts and missed dwell events remain open.

## V1.1 · Reliability branch

- [x] Frozen 38-event baseline, CPU detector comparison and confidence sweep
- [x] Timestamp-aware tracking and edge stability checks
- [x] Incident migration, transactional review, timeline evidence and analytics
- [x] Four guided scenarios with experimental object controls hidden
- [x] Separate recording check, backend and browser verification, documentation
- [ ] Improve low coverage of distant people and prolonged visits. Evaluate on independent sites with manual event labels before any broader accuracy claim.

Results and reproduction steps are in [RELIABILITY.md](RELIABILITY.md). New site validation remains optional under DATA-01. No GitHub release was requested.

## Local reliability follow-up

- [x] RegionForm and dashboard support keyboard points and region load recovery. Added browser regression in workflow.spec.ts.
- [x] Removed unused executable dependency from pyproject and uv.lock. Generated DEPENDENCIES.csv with scripts/licenses.py.
- [x] Backend 109 passed, browser 7 passed, build passed. See TEST_REPORT.md for reproduction. No manual action needed.
- [ ] Next evaluate prolonged visits on independently labeled scenes. No detector changes in this phase.

## V1.3 association audit

- [x] Reconciled 19 cached predictions with the CAVIAR scorecard. Flagged two credited cases and computed per-kind sensitivity in DIAGNOSTICS13.md.
- [x] Reviewed all nine missed visits separately from the disputed positive. See DIAGNOSTICS13.md for per-window results and the two-pixel visibility flag.
- [x] Compared five cached detectors across nine identical missed visits. None sustained a matched track. See DIAGNOSTICS13.md.
- [x] Reviewed 18 sampled crops and measured unassigned overlap on all 381 shared-miss observations. See DIAGNOSTICS13.md.
- [x] Reviewed 39 full-frame samples for all 13 visits. Separate size, view and visibility counts in DIAGNOSTICS13.md show that these factors coincide in this sample.
- [ ] Compare multiple person sizes within each camera view on independent recordings under DATA-01.
- [x] MOT15 size check on KITTI-17 and TUD-Stadtmitte. Only KITTI spans all three groups. See DIAGNOSTICS13.md. Both are now development recordings.
- [x] Traced 33 small misses across four KITTI trajectories and compared MOT15 track continuity. See DIAGNOSTICS13.md.
- [x] Audited 35 post-gap and five adjacent ID changes. Compared four settings on MOT15 crossings and visits. See DIAGNOSTICS13.md.
- [x] Compared 21 / 0.10 across five MOT17/20 views with and without crops. Retain 0.15. See DIAGNOSTICS13.md.
- [x] Reconciled all 255 crop-mode misses. Development evaluation closed in [V13_CLOSEOUT.md](V13_CLOSEOUT.md).
- [ ] Independent acceptance remains open under DATA-01. Keep firearm research separate and disabled in the demo.
