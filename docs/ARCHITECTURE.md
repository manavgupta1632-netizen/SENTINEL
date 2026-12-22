# SENTINEL ARCHITECTURE
## Runtime

```mermaid
flowchart LR
 Browser[React dashboard] -->|same origin HTTP| API[FastAPI]
 API -->|upload| U[Local source]
 API -->|control| W[One worker thread]
 U --> P[PyAV frames and PTS]
 P --> D[CPU YOLOX or explicit mock]
 D --> B[ByteTrack and bounded trails]
 D --> K[Optional knife channel]
 K --> R[Frame-only candidate review]
 R --> DB
 B --> G[Geometry and time rules]
 G --> E[Dedup and explanations]
 E --> I[Session incident index]
 I --> DB[(SQLite)]
 B --> O[Annotated MP4]
 W --> P
 API --> DB
 Browser -->|review| API
```

## Relational model

```mermaid
erDiagram
 VIDEOS ||--o{ ZONES : defines
 VIDEOS ||--o{ SESSIONS : analyzed
 MODELS ||--o{ SESSIONS : uses
 MODELS ||--o{ EVALUATIONS : measured
 SESSIONS ||--o{ TRACKS : contains
 SESSIONS ||--o{ INCIDENTS : groups
 INCIDENTS ||--|{ EVENTS : contains
 EVENTS ||--|| EVIDENCE : supports
 EVENTS ||--o{ REVIEWS : audited
```

The migration list in backend/app/database/store.py defines columns and foreign keys. SQLite user_version controls sequential upgrades. settings is a singleton. Session records freeze configuration, the region list and model checksum. Track rows store first and last video time. Event track numbers are local to the session. Snapshots and optional short clips share an event transaction. File deletion and SQL deletion are separate operations.

Each run owns its detector, tracker, trajectories and rules. A control lock serializes run starts, stops and source removal. A threading event blocks paused work. Shutdown signals stop and joins the thread. Startup marks unfinished jobs interrupted. Use a single server process. React polls while a run is active. A new run is required to apply settings or geometry edits.

Schema 2 places each legacy observation in a separate incident to preserve reviews. New observations can share an incident within one session, zone and temporary ID. The raw event and its evidence stay paired. Whole-incident decisions append a review per event in a single transaction. Mixed decisions display as pending. See [reliability notes](RELIABILITY.md).

## V1.2

Schema 3 adds nullable duration, active_seconds, cpu_percent and output_bytes columns to sessions. Session history and incidents are preserved. The API reads the local development report separately from SQLite test-manifest results. The application never runs the benchmark on page load.
