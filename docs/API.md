# HTTP API

A missing recording preview returns 404 from GET /api/videos/{id}/media. Starting a session without its original input returns 409 before a session is created. For MPEG uploads a converted preview may still exist. It cannot replace the original analysis input. A decoder failure during analysis sets the session to failed and returns a readable message without the local decoder path.

GET /api/benchmarks/density returns paired standard and crop aggregate rows from reports/v13/holdout/density.csv. Missing data returns an empty list. GET /api/benchmarks/density.csv downloads the same validated fields or returns 404 if absent. Invalid pairs or counts return 422. Precision, recall and F1 are recalculated from counts. Raw tracks and extra input columns are excluded.

Session responses include sampled peak RSS in MiB (`ram`) and cumulative process CPU percentage normalized by logical processor count (`cpu_percent`) during processing. For a stopped session, `seconds` is the timestamp of the last rendered frame. The optional boolean `zone_resize_guard` is accepted in the full settings object and defaults to false.

The crop modes also accept unique current-frame matches to strong crop evidence less than 0.2 seconds old at IoU ≥ 0.60. A weaker proposal must meet at least four ninths of the configured confidence and the detector floor of 0.10. This flag alone cannot activate an ID. At high sampling rates four agreeing full-frame observations among the last five within 0.2 seconds can shorten the three crop checks below to two. No extra model passes are used.

GET and PUT /api/config include `focus_mode` (off, adaptive, crop, both) and `focus_region` (left, top, right, bottom). Coordinates are normalized to 0–1. Minimum width and height are 0.05. Existing settings default to off with [0.25, 0, 0.75, 0.8]. Changes apply to future sessions.

Adaptive activation requires five observations with consecutive overlap ≥ 0.45 and gaps at most 0.5 seconds. Height must be ≤ 16% of the frame and confidence ≥ 80% of the configured threshold, subject to a 0.10 floor. A crop candidate must be ≤ 22% of frame height, clear internal crop edges and meet the configured threshold. An unmatched crop box also needs at least 0.65 confidence. A crop box can replace one overlapping weak full-frame detection. Higher-confidence existing detections are preserved.

Tracking preserves the original full-frame coordinates and scores. Adaptive promotion is suppressed near recently active boxes. A crop can support a weak full-frame detection at or above two thirds of the configured threshold when the crop scores at least 0.60 and the configured threshold, with IoU ≥ 0.70. This requires three successive crop checks, or two when processed frames are at least 0.2 s apart. Adjacent full-frame boxes across those checks must overlap by more than 0.60 IoU. Unassigned proposals may fill a unique recent gap at IoU ≥ 0.50 for up to 0.4 s within the tracker buffer. A gap fill does not refresh the recovery window.

Open [Swagger UI](http://127.0.0.1:8000/docs) or [/openapi.json](http://127.0.0.1:8000/openapi.json) on the running service. The generated schema is authoritative for parameter types. Use the same origin. All paths below start with /api.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Version, CPU, model file presence, verified object model and sample flags, active job |
| GET, PUT | /config | Read or replace all defaults |
| POST | /videos | Multipart file field, 1 GiB application limit |
| GET | /videos | Newest uploads first |
| POST | /demo | Optional scenario query parameter accepts grid, movement, border, dwell, fence or knife |
| DELETE | /videos/{v} | Remove recording and dependents |
| GET | /videos/{v}/media | Preview original |
| GET, POST | /videos/{v}/zones | List or add normalized shapes |
| PUT, DELETE | /videos/{v}/zones/{i} | Replace or delete a region |
| POST | /videos/{v}/sessions | Begin background analysis. Optional ?knife_review=true for controlled uploads |
| GET | /sessions, /sessions/{s} | List runs or poll one |
| POST | /sessions/{s}/{action} | pause, resume or stop |
| GET | /sessions/{s}/preview | Current JPEG |
| GET | /sessions/{s}/output | Finalized MP4 |
| GET | /events | Filter by session or status |
| PUT | /events/{i} | JSON status, one of pending, confirmed, dismissed, uncertain |
| GET | /events/{i}/evidence | JPEG, or MP4 with ?clip=true |
| GET | /analytics | Recording counts, or ?demo=true |
| GET | /benchmarks/visits | Aggregate MOT17 prolonged visits by sampling rate. Empty list if reports are absent. Invalid counts return 422. |
| GET | /evaluations | Saved comparisons |

Example zone body

```json
{"name":"East","kind":"zone","dwell":2,"points":[[0.25,0.2],[0.75,0.2],[0.75,0.85],[0.25,0.85]]}
```

Video and session keys are server-generated UUID hex strings. Status 409 indicates a conflict such as an active job, 422 invalid data, 404 missing media or record. A run can fail after start. Poll status and inspect error. No push notifications.

## Version 1.0

POST /api/demo?scenario=knife constructs a short local video from the verified still. Source demo values are 0 for recordings, 1 for synthetic motion and 2 for the licensed still. Analytics groups 1 and 2 under demos. The aggregate export uses the keys recordings and demos. Object events use null track. The session config records the chosen knife_review flag, which is set per run. POST /api/videos/{v}/sessions?knife_review=true requires the verified model. No object check is applied to synthetic tracks.
MPEG program and elementary streams with .mpg or .mpeg suffix are accepted. The original is analyzed locally while /media returns a converted silent MP4 preview.

## Incident review in 1.1

GET /api/incidents accepts optional session and status. Each record has id, status and a chronological timeline of event objects. Use the event ID for evidence. PUT /api/incidents/{id} takes a JSON body such as `{"status":"confirmed","last_event":12}`. Supply the last timeline event ID you reviewed. A stale ID returns 409 and a missing incident returns 404. Reload and review new evidence. The individual event endpoints remain available. Analytics reports raw observations by kind and incident totals by review status. Research-only object endpoints are absent from the main demonstration.

## V1.2 endpoints

- GET /api/storage returns bytes for uploads, output videos, SQLite including snapshots, and free drive space. It excludes reports, weights and training data.
- GET /api/comparison returns the local development report, null if absent, or 422 for an unreadable report.
- GET /api/comparison/{section}.csv downloads versions, cases or runs. Each CSV covers the complete section.
- GET /api/comparison/clip/{index} streams the matching indexed benchmark clip from datasets/cctv/extra. Missing clips return 404. Changed content returns 409.
- Session responses now include duration, active_seconds, cpu_percent and output_bytes. Older rows may have nulls. Duration is a display hint.
