import { useEffect, useState } from "react";
import { api } from "../services/api";

type Row = {
  model: string;
  subset: string;
  buffer: number;
  confidence: number;
  tp: number;
  fn: number;
  fp: number;
  precision: number | null;
  recall: number | null;
  f1: number | null;
};

const percent = (x: number | null) =>
  x === null ? "—" : (100 * x).toFixed(1) + "%";

type VisitRun = Pick<
  Row,
  "tp" | "fp" | "fn" | "precision" | "recall" | "f1"
> & {
  hz: number;
  timed: number;
  initial: [number, number];
  later: [number, number];
  switches?: number;
  previous_switches?: number;
  previous_extras?: number;
};

export function VisitComparison() {
  const [runs, setRuns] = useState<VisitRun[]>();
  const [error, fail] = useState("");
  useEffect(() => {
    api<VisitRun[]>("/benchmarks/visits")
      .then(setRuns)
      .catch((e) => fail(String(e)));
  }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!runs) return <progress aria-label="Loading visit results" />;
  if (!runs.length) return null;
  return (
    <article
      id="visit-comparison"
      style={{ marginBottom: 16, overflow: "auto" }}
    >
      <h2>Prolonged visits · MOT17</h2>
      <p>
        YOLOX-S at 0.45 confidence · 55 seconds across two recordings. These
        references come from box annotations. No reviewer has independently
        labelled the visits.
      </p>
      <table aria-label="Prolonged visit results">
        <thead>
          <tr>
            {[
              "Sampling",
              "Already inside",
              "Later visits",
              "Time matches",
              "Time + overlap",
              "ID switches",
              "Extra",
              "Missed",
              "Precision",
              "Recall",
              "F1",
            ].map((label) => (
              <th key={label}>{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.hz}>
              <td>{run.hz} Hz</td>
              <td>{run.initial.join(" / ")}</td>
              <td>{run.later.join(" / ")}</td>
              <td>{run.timed}</td>
              <td>{run.tp}</td>
              <td>
                {run.switches === undefined
                  ? "—"
                  : `${run.previous_switches} → ${run.switches}`}
              </td>
              <td>
                {run.previous_extras === undefined
                  ? run.fp
                  : `${run.previous_extras} → ${run.fp}`}
              </td>
              <td>{run.fn}</td>
              <td>{percent(run.precision)}</td>
              <td>{percent(run.recall)}</td>
              <td>{percent(run.f1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Arrows compare the original and revised settings. ID switches are
        counted across the whole recording, including gaps. Multiple people can
        reach two seconds together. Scores require a match within half a second
        and a consistent track overlapping the labelled person in at least half
        the sampled frames. Sampling rate shows how many frames were evaluated
        per second of source video.
      </p>
    </article>
  );
}

export default function Benchmarks() {
  const [rows, setRows] = useState<Row[]>();
  const [subset, select] = useState("development");
  const [error, fail] = useState("");
  useEffect(() => {
    api<Row[]>("/benchmarks")
      .then(setRows)
      .catch((e) => fail(String(e)));
  }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <progress aria-label="Loading detector scores" />;
  if (!rows.length) return null;
  const scores = rows
    .filter((r) => r.subset === subset)
    .sort((a, b) => (b.f1 ?? -1) - (a.f1 ?? -1));
  return (
    <article id="benchmarks" style={{ marginBottom: 16, overflow: "auto" }}>
      <h2>Local detector comparison</h2>
      <label>
        Recording set{" "}
        <select value={subset} onChange={(e) => select(e.target.value)}>
          <option value="development">Development · nine excerpts</option>
          <option value="validation">
            Same-site validation · three excerpts
          </option>
        </select>
      </label>
      <p>
        Provisional event scores from CAVIAR box labels. Independent testing is
        still required for the 70% precision, recall and F1 target.
      </p>
      <table>
        <thead>
          <tr>
            {[
              "Model",
              "Confidence",
              "Track buffer",
              "Matched",
              "Extra",
              "Missed",
              "Precision",
              "Recall",
              "F1",
            ].map((title) => (
              <th key={title}>{title}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {scores.map((r) => (
            <tr key={[r.model, r.confidence, r.buffer].join("-")}>
              <td>{r.model}</td>
              <td>{r.confidence}</td>
              <td>{r.buffer}</td>
              <td>{r.tp}</td>
              <td>{r.fp}</td>
              <td>{r.fn}</td>
              <td>{percent(r.precision)}</td>
              <td>{percent(r.recall)}</td>
              <td>{percent(r.f1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </article>
  );
}

type DensityRow = Pick<Row, "tp" | "fp" | "precision" | "recall" | "f1"> & {
  scene: string;
  mode: "standard" | "crop";
  mean_boxes: number;
  box_recall: number;
  visits: number;
  switches: number;
};

export function DensityComparison() {
  const [rows, setRows] = useState<DensityRow[]>();
  const [error, fail] = useState("");
  useEffect(() => {
    api<DensityRow[]>("/benchmarks/density")
      .then(setRows)
      .catch((e) => fail(String(e)));
  }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <progress aria-label="Loading recording comparison" />;
  if (!rows.length) return <p>No local recording comparison available.</p>;
  return (
    <article className="density">
      <div className="toolbar">
        <h2>Recording comparison</h2>
        <a href="/api/benchmarks/density.csv" download>
          Download comparison CSV
        </a>
      </div>
      <p>
        YOLOX-S · 5 Hz · 15 seconds per recording. People per frame is the
        average annotated count. Box recall measures person detection. Event
        scores measure two-second visits derived from trajectories. These are
        research results, not independent human event labels.
      </p>
      <div
        className="tableScroll"
        tabIndex={0}
        role="region"
        aria-label="Scroll recording results"
      >
        <table aria-label="Recording comparison">
          <thead>
            <tr>
              {[
                "Recording",
                "People/frame",
                "Mode",
                "Box recall",
                "Visits matched",
                "Extra alerts",
                "Precision",
                "Recall",
                "F1",
                "ID switches",
              ].map((label) => (
                <th key={label} scope="col">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.scene + r.mode}>
                <th scope="row">{r.scene}</th>
                <td>{r.mean_boxes.toFixed(1)}</td>
                <td>{r.mode === "crop" ? "Crop" : "Standard"}</td>
                <td>{percent(r.box_recall)}</td>
                <td>
                  {r.tp} / {r.visits}
                </td>
                <td>{r.fp}</td>
                <td>{percent(r.precision)}</td>
                <td>{percent(r.recall)}</td>
                <td>{percent(r.f1)}</td>
                <td>{r.switches}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}
