# SENTINEL 1.1 · Fixed-camera incident review

The local dashboard offers four guided scenarios. It groups related observations for human review. Use a fixed camera and authorized recordings. The prototype misses people and events. A quiet timeline cannot establish that a scene was clear.

## Measured results

We froze the previous nine annotated excerpts, region coordinates and event references before changing the rules. The comparison covers 1,120 frames and 38 reference observations. Each match requires the same recording, zone and kind within 0.5 seconds, one-to-one. It does not check direction or person identity. The controls and physical fence examples are described in [CCTV testing](CCTV_TESTS.md).

| Configuration | Matches | Extra | Missed | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 1.0 YOLOX 0.45 | 16 | 11 | 22 | 59.3% | 42.1% | 49.2% |
| 1.1 OpenCV HOG pedestrian SVM | 2 | 0 | 36 | 100% | 5.3% | 10.0% |
| **1.1 YOLOX 0.45** | **16** | **9** | **22** | **64.0%** | **42.1%** | **50.8%** |
| 1.1 YOLOX 0.35 | 17 | 15 | 21 | 53.1% | 44.7% | 48.6% |
| 1.1 YOLOX 0.25 | 17 | 11 | 21 | 60.7% | 44.7% | 51.5% |

Keep the default at 0.45. At 0.25 the extra match came with two more unmatched observations, one extra prolonged-presence alert and 10 estimated ID switches versus 4. HOG emitted just two events. Its built-in positive detections were passed to the tracker as accepted boxes with unit score. Its score scale is different from YOLOX. Existing local confidence settings are preserved.

In this single CPU pass HOG averaged 63.7 inference frames/s and YOLOX 5.12. Peak process RSS samples were about 330 and 444 MiB. These figures exclude encoding, UI and evidence latency. The second detector ran in the same process. The comparison reuses cached detections across tracker settings. No GPU or real-time performance claim follows.

At 0.45 the timestamp-aware replay changed the estimated ID switch count from 6 to 4 using the same detector boxes and the previous nominal clock as control. The tracker output matched 900 of 2,831 annotated boxes at IoU 0.5. Precision was 72.7% and recall 31.8%. The reference includes partial boxes and some unlabelled people may appear. The evaluator counts changes between consecutive matched IDs for each labelled target, including after gaps. Event timing error averaged 0.08 s for matched observations only.

## Remaining gaps

- The proposed 85% precision, 80% recall and 80% F1 goals remain unmet. Both versions matched 4 of 13 prolonged visits. Four regions with missed visits had no tracked box base inside them in the 0.45 replay. These were the front shop view, crowd hall, Browse1 lobby and Walk1 waiting area. The longest Walk2 far-zone track inside lasted 0.84 s against a 2 s threshold. Check detection and association before adjusting timers.
- A separate post-selection test used the first 120 frames each of Walk3 and Meet_WalkTogether1 from the same [CAVIAR lobby](https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/), EC Funded CAVIAR project/IST 2001 37540, CC BY-SA. XML box bases moving upward supplied a separate reference for this specific path. Walk3 matched a crossing at 2.92 s and strip exit at 3.32 s but missed strip entry at 2.48 s. The second window had no annotated people and produced no alerts. These same-site checks do not replace independently labelled visits at new sites.
- The 100-frame railing stress test produced one review card with five transitions at 1.20, 2.93, 3.27, 3.80 and 4.07 s on track 0. This is a grouping result only. Physical passage, intent and ownership cannot be inferred. Different IDs remain separate even if a human suspects a broken track.
- Experimental object assessment remains hidden from Monitoring and guided demos. Historical records and explicit research APIs remain available. The prior knife benchmark missed 19 of 19 examples. No new positive validation was performed.

## Runtime behavior

ByteTrack receives video presentation time. Tests cover 15, 25 and 60 Hz. A restricted polygon change within 0.015 normalized units of an edge requires another supporting observation after 0.12 s or a deeper move. The existing 0.004 deadband remains. A brief shallow visit may be missed. A gap over one second clears visit state. Pause does not count as video time.

A new restricted entry starts a new review. A fence return within 0.5 s of exit on the same session, track and region shares a timeline. Faster separate visits may share a card but each fence transition keeps its own evidence. Line crossings remain separate. New observations after review reopen the group as pending. Legacy events migrate individually. Back up old local data before first launch.

## Reproduce locally

Use the existing V1.0 local reports and source windows from CCTV_TESTS.md. The first invocation freezes reports/extra and reports/fence results for the nine clips under reports/reliability/baseline.json. Preserve that file. Rebuilding old reports with new rules invalidates the comparison. Recordings, labels, inference caches and raw output stay out of Git. Cached results apply only to the tested weights and preprocessing. Use a fresh report folder with the same frozen baseline after a model change.

```powershell
.\.venv\Scripts\python.exe -m scripts.reliability
.\.venv\Scripts\python.exe -m scripts.check_recordings
.\.venv\Scripts\python.exe -m pytest -q backend/tests
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend test
uv lock --offline --check --cache-dir .cache/uv
```

The separate check expects Walk3.mpg, wk3gt.xml, Meet_WalkTogether1.mpg and mwt1gt.xml in datasets/cctv/holdout. The first 1,500,000 bytes of each MPEG and the full XML were obtained from the corresponding CAVIAR scene folders. The replay MP4s are silent 25 Hz derivatives. Use the source files only with appropriate permission. See MANUAL_TASKS.md for independent evaluation inputs.
