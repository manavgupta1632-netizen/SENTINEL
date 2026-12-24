# SENTINEL — AI-Powered Perimeter Surveillance and Intrusion Detection System

A single-user research application for local, authorized video analysis. Events describe observed movement. A reviewer decides whether the observation is supported. There is no identity matching, intent scoring, enforcement or dispatch.

## V1.3 development build

The [evaluation summary](docs/V13_SUMMARY.md) separates box accuracy, event matching, evidence checks and CPU performance. Model Evaluation can display and export the local recording comparison when its aggregate CSV is available.

The standard launcher uses two inference threads by default. In Settings, select one CPU inference thread to reduce load further and save before starting a new analysis. Training is optional and never starts with the dashboard.

See the [local model comparison and test procedure](docs/V1.3_REPORT.md). The dashboard uses the detector saved in Settings. Open Model Evaluation to compare local runs. No independent 70% performance claim has been established. Private media stays on the laptop.

## Version 1.2 - Evaluation and reliability

[Implementation plan](docs/V1.2_PLAN.md) | [Measured results and limitations](docs/V1.2_REPORT.md) | [Evaluation guide](docs/EVALUATION.md)

Model Evaluation displays a local development comparison when available. Open a case to inspect its source recording. Export CSV or use Print / Save PDF. Imported test manifests remain separate. A fresh checkout has no local benchmark recordings or measured runs. The application does not display substitute numbers.

## Version 1.1 - Fixed-camera review

Open Monitoring, choose one of four synthetic scenarios and press Start. Select an incident to review each observation, its snapshot and any clip. A decision applies to the whole timeline. Prior event reviews remain available. Use authorized fixed-camera recordings. A fence observation describes image-region occupancy only.

The experimental object module is hidden from the main demonstration pending independent validation. It missed all 19 labelled knife examples. No possession or intent inference is supported.

[Scenario guide](docs/DEMONSTRATION.md) - [Reliability comparison and remaining gaps](docs/RELIABILITY.md)

Before upgrading an existing installation, stop the old server and back up sentinel.db and local media. Startup migrates SQLite to schema 3. An older application cannot open the upgraded database.

## Run this workspace

From PowerShell in this directory run `.\start.cmd` and open [Monitoring](http://127.0.0.1:8000). Stop with Ctrl+C. The built UI and Python API share a loopback port. Use one instance. If already running, open the link directly.

Choose **Synthetic demo**, open **Zone Editor**, draw a polygon over the middle of the grid, save and start. The demo uses simulated detections. See the [walkthrough](docs/DEMONSTRATION.md) and [user manual](docs/USER_MANUAL.md).

## Fresh installation

Use 64-bit Windows with PowerShell or a recent x86-64 Linux desktop, uv, Node 24 with npm and Chrome. Windows was tested. On Debian/Ubuntu install libgl1 and libglib2.0-0 if missing. The project has no GPU requirement. Run from the repository root. Network access is needed for initial dependencies and assets. Review [model and dependency choices](docs/DECISIONS.md).

Windows PowerShell

```powershell
uv python install 3.11
uv venv --python 3.11
uv sync --locked
.\.venv\Scripts\python.exe scripts/model.py
npm.cmd --prefix frontend ci --ignore-scripts
npm.cmd --prefix frontend run build
.\start.cmd
```

Linux

```bash
uv python install 3.11
uv venv --python 3.11
uv sync --locked
.venv/bin/python scripts/model.py
npm --prefix frontend ci --ignore-scripts
npm --prefix frontend run build
.venv/bin/python start.py
```

The model is optional for the synthetic demonstration. The download script checks SHA-256 and refuses to overwrite a different model. The browser never sends recordings to a model service. Settings and results persist locally. **Startup removes sources older than the configured retention period**, initially 30 days. Keep original research files outside the application's uploads folder.

## Development and verification

For commands below use `uv run --locked python` as shown, or use the environment's Python directly. In PowerShell use npm.cmd if script execution is restricted.

```bash
uv run --locked python -m uvicorn backend.app.api.main:app --host 127.0.0.1 --port 8000
# Separate terminal for Vite development only
npm --prefix frontend run dev
```

Open http://127.0.0.1:5173 for Vite. Rebuild before testing or using start.py. The browser test starts its own temporary service on 8793. To include optional OpenCV smoke checks on a clean checkout, fetch the public sample as described in [Dataset](docs/DATASET.md).

```bash
uv run --locked python -m pytest -q
npm --prefix frontend run build
npm --prefix frontend test
uv run --locked python -m scripts.evaluate
uv run --locked python -m scripts.export
```

The evaluation command writes reports/smoke.json. Export writes reports/summary.json with aggregate counts and run statistics, excluding file names and media. Review before sharing. For a labelled comparison use `uv run --locked python -m scripts.evaluate datasets/manifest.json`. See [the evaluation protocol](docs/EVALUATION.md).

## Project index

[Architecture and database](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Environment](docs/ENVIRONMENT.md) · [Progress](docs/PROGRESS.md) · [Testing](docs/TEST_REPORT.md) · [Comparison](docs/MODEL_COMPARISON.md) · [Limitations](docs/KNOWN_LIMITATIONS.md) · [Optional research inputs](docs/MANUAL_TASKS.md)

## Surveillance recording tests

See [CCTV results and replay guide](docs/CCTV_TESTS.md) for the original MPEG versus MP4 comparison and the failed 19-image knife check. The object module is experimental and missed every labelled knife in that exercise.
