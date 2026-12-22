# SENTINEL TEST_REPORT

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

The same uploaded sample produced no candidate by default and one when explicitly enabled. No candidate appeared on the basketball control. Raw kitchen stills produced different maximum class scores. Santoku scored 0.369 and Chef's knife scored 0.244, a miss at the 0.30 prototype threshold. These development samples informed the exercise and are not held-out validation. No firearm or person-carrying-weapon test was performed.

Reproduce in the activated environment with python -m pytest -qs backend/tests/test_scenarios.py backend/tests/test_objects.py, then npm.cmd --prefix frontend run build and npm.cmd --prefix frontend test. Fetch the model and Santoku fixture per README before running. Use the optional basketball sample for the negative control.
## CCTV regression update
See [CCTV testing](CCTV_TESTS.md). The final backend run passed 27 tests with one Starlette deprecation warning. The production frontend built and all three Chrome workflows passed before the final backend-only MPEG source retention change. The real-image knife benchmark failed despite passing workflow tests.
Additional recording run covered 820 frames across seven excerpts. See [CCTV checks](CCTV_TESTS.md). Backend regression suite passed 27 tests in 58.24 s with one Starlette deprecation warning.
See [physical fence and lobby tests](CCTV_TESTS.md#physical-fences-and-additional-lobby-checks) for the seven API runs and their limitations.

## V1.1 final verification

33 backend cases passed in 37.54 seconds with one Starlette TestClient deprecation warning. Three Chrome workflows passed in 1.4 minutes after updating the previous disabled-control expectation to check that experimental controls are absent. Production TypeScript and Vite build passed with lucide-react module directive warnings. Ruff F and E401 checks, Git whitespace and offline uv lock checks passed. No failing automated cases remain. Tests used isolated databases, including a version 1 fixture. See [the measured limitations](RELIABILITY.md) before interpreting these results.

## V1.2 verification

39 backend tests passed in 42.15 s. Four Chrome workflows passed in 1.4 minutes. The build, Ruff F/E401 and offline lock checks passed. Starlette reported a TestClient deprecation warning. Vite reported ignored lucide-react client directives. Variable-rate metadata initially reported 0.393 s for a final frame at 0.600 s. The added guard suppresses the estimate for this inconsistent header. Video timestamps remain authoritative. See [release report](V1.2_REPORT.md).
