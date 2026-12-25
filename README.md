# SENTINEL

**AI-powered perimeter surveillance and intrusion detection system**

SENTINEL is a local computer vision application for reviewing authorized fixed-camera recordings. Draw a region or boundary, run an analysis, then select an observation to see the video timestamp, supporting frame and rule that produced it.

**V1.3 · Academic prototype** &nbsp; | &nbsp; [Evaluation report](docs/V13_CLOSEOUT.md) · [User guide](docs/USER_MANUAL.md) · [Architecture](docs/ARCHITECTURE.md) · [Test report](docs/TEST_REPORT.md)

![Dashboard with a simulated fence strip, temporary track and separate entry and exit observations](docs/monitoring-v13.png)

*Built-in simulation. The displayed processing speed reflects simulated detections.*

## What the system observes

| Scenario | Rule | What to inspect |
|---|---|---|
| Restricted movement | Detect entries, exits, repeat visits and repeated turns | The sequence of observations for a temporary track |
| Virtual boundary | A tracked position crosses a finite line | Crossing time and image direction |
| Prolonged presence | A track remains inside a polygon for a configured duration | Elapsed video time and supporting observations |
| Fence region | A tracked position enters or leaves a marked strip | Entry and exit on the incident timeline |

A fence region measures occupancy in the image. It cannot establish physical contact with a fence. The application does not identify people, determine intent or initiate an enforcement action.

## Quick start

Install Git, [uv](https://docs.astral.sh/uv/), Node.js 24 with npm, and Chrome. The backend uses Python 3.11 and runs on a CPU. Initial installation requires internet access. The four built-in scenarios work without downloaded model weights, datasets or credentials.

### Windows PowerShell

~~~powershell
git clone https://github.com/manavgupta1632-netizen/SENTINEL.git
cd SENTINEL
uv python install 3.11
uv sync --locked --python 3.11
npm.cmd --prefix frontend ci --ignore-scripts
npm.cmd --prefix frontend run build
.\start.cmd
~~~

### Linux

On Debian or Ubuntu, install libgl1 and libglib2.0-0 if required by OpenCV. Windows is the tested platform for this submission.

~~~bash
git clone https://github.com/manavgupta1632-netizen/SENTINEL.git
cd SENTINEL
uv python install 3.11
uv sync --locked --python 3.11
npm --prefix frontend ci --ignore-scripts
npm --prefix frontend run build
.venv/bin/python start.py
~~~

Open **[SENTINEL on localhost](http://127.0.0.1:8000)**. The dashboard and API share one server. Leave the terminal open and press **Ctrl+C** to stop it. For later sessions, run only the last command from the project directory.

## First demonstration

1. In **Monitoring**, select **Fence region** under **Scenario demos** and click **Start**.
2. Wait for completion. The feed lists fence entry and exit separately. Click the exit to open its evidence.
3. In **Event History**, compare the two timestamps and snapshots within the same incident. A review decision applies to the whole incident.
4. Open **Analytics** and select **Demo sources**. Then try **Loitering** to see how the dwell threshold changes the timeline.

These scenarios use simulated tracks. They demonstrate event rules and the review workflow. Real detector performance is measured separately.

## Analyze an authorized recording

Stop the server. Run the following from the repository root to download the YOLOX-S ONNX checkpoint and verify its SHA-256 checksum.

~~~bash
uv run --locked python scripts/model.py
~~~

Restart SENTINEL. Select **Upload video**, choose a short fixed-camera recording and open **Zone Editor**. Draw a polygon or line, give it a name and click **Save region**. Return to Monitoring and click **Start**. Use **Show source** and **Show output** after processing to compare the original and annotated video.

- The default confidence threshold is 0.45 and the input resolution setting is 640. On a laptop, choose one CPU inference thread in Settings to reduce load.
- Region vertices can be entered as percentages using the keyboard. Save each region before starting the analysis.
- **Model Evaluation** displays saved experiments when available. A fresh clone contains no private recordings or local benchmark results.

## Architecture

~~~mermaid
flowchart LR
    A[Authorized video] --> B[YOLOX-S person detection]
    B --> C[ByteTrack temporary tracks]
    C --> D[Spatial and timing rules]
    E[Simulated tracks] --> D
    D --> F[SQLite incidents and local evidence]
    F --> G[Human review and analytics]
~~~

| Layer | Technology |
|---|---|
| Dashboard | React, TypeScript, Vite, SVG overlays, Recharts |
| API and processing | Python 3.11, FastAPI, Pydantic, background worker |
| Video and inference | PyAV, OpenCV, ONNX Runtime, NumPy, ByteTrack |
| Geometry and persistence | Shapely, SQLite, local evidence files |
| Verification | Pytest, Playwright, TypeScript |

## Evaluation and limitations

The following development results use events derived from annotated pedestrian positions. Each row is a separate task. Repeated frames from a recording are not independent test cases.

| Workload | Matched / reference events | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| MOT15 virtual crossings | 7 / 11 | 100.00% | 63.64% | 77.78% |
| MOT15 prolonged presence | 4 / 13 | 33.33% | 30.77% | 32.00% |
| Five MOT17/20 views, prolonged presence with crop processing | 56 / 311 | 34.36% | 18.01% | 23.63% |

Small or partially visible people, overlapping tracks and camera movement can cause missed visits or extra alerts. The project has **not met the independent acceptance target of 70% each for event precision, recall and F1**. Use it for supervised academic demonstrations and research. Real-time performance and operational suitability remain unverified.

See the [evaluation protocol](docs/EVALUATION.md), [dataset provenance](docs/DATASET.md) and [detailed comparisons](docs/DIAGNOSTICS13.md).

## Verification

Run from the repository root after building the dashboard. In PowerShell, use npm.cmd in place of npm if required.

~~~bash
uv run --locked python -m pytest -q -rs
npm --prefix frontend test -- --workers=1
~~~

The browser suite starts an isolated server on port 8793. Five backend checks require optional local assets and skip on a clean checkout. The [test report](docs/TEST_REPORT.md) distinguishes those checks from the asset-free run.

For API exploration, open [Swagger UI](http://127.0.0.1:8000/docs) or [health status](http://127.0.0.1:8000/api/health) while the application is running. For an evaluation smoke test and a local aggregate export, use the following commands.

~~~bash
uv run --locked python -m scripts.evaluate
uv run --locked python -m scripts.export
~~~

## Data handling

Run one server on the local machine. Keep the loopback binding. The prototype is designed for one reviewer. Video processing happens locally. Recordings, evidence, database files, model weights and generated reports are excluded from Git.

**Retention policy** — Startup purges sources older than the configured retention period, initially 30 days. Preserve original footage separately. Before upgrading an existing installation, stop the server and back up sentinel.db and local media. Startup can migrate the database.

[API reference](docs/API.md) · [Model and dependency choices](docs/DECISIONS.md) · [Dependency inventory](docs/DEPENDENCIES.csv) · [Known limitations](docs/KNOWN_LIMITATIONS.md)
