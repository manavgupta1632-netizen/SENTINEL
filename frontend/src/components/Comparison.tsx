import { useState, useEffect } from "react";
import { api } from "../services/api";

type Counts = {
  tp: number;
  fp: number;
  fn: number;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  duplicates: number;
  mae_seconds: number | null;
};
type Case = {
  scene: string;
  zone: string;
  kind: string;
  status: string;
  expected: number | null;
  actual: number | null;
};
type Run = {
  scene: string;
  frames: number;
  wall_seconds: number;
  full_fps: number;
  mean_ms: number;
  cpu_percent: number;
  ram: number;
  output_bytes: number;
  incidents: number;
  model: string;
};
type Report = {
  source: string;
  scope: string;
  versions: (Counts & { version: string })[];
  kinds: (Counts & { kind: string })[];
  cases: Case[];
  runs: Run[];
};
const pct = (n: number | null) =>
  n == null ? "—" : (100 * n).toFixed(1) + "%";
const seconds = (n: number | null) => (n == null ? "—" : n.toFixed(2) + " s");

export default function Comparison() {
  const [data, setData] = useState<Report | null>();
  const [error, setError] = useState("");
  const [status, filter] = useState("discrepancies");
  const [focus, inspect] = useState<Case>();
  const [missing, unavailable] = useState(false);
  const [scene, select] = useState("");
  useEffect(() => {
    api<Report | null>("/comparison")
      .then(setData)
      .catch((e) => setError(String(e)));
  }, []);
  if (error) return <article role="alert">{error}</article>;
  if (data === undefined) return <article>Loading comparison…</article>;
  if (!data)
    return (
      <article>
        <h2>Development comparison</h2>
        <p>
          No local benchmark yet. Run python -m scripts.release with the frozen
          fixtures to generate one.
        </p>
      </article>
    );
  const latest = data.versions[data.versions.length - 1];
  const rows = data.cases.filter(
    (c) =>
      (!scene || scene === c.scene) &&
      (status === "all" ||
        status === c.status ||
        (status === "discrepancies" && c.status !== "matched")),
  );
  const total = data.runs.reduce((n, r) => n + r.frames, 0);
  const elapsed = data.runs.reduce((n, r) => n + r.wall_seconds, 0);
  const max = Math.max(...data.runs.map((r) => r.full_fps), 1);
  return (
    <section className="comparison">
      <article>
        <small>SENTINEL - V1.2 / Model evaluation</small>
        <div className="toolbar">
          <h2>{data.source}</h2>
          <div className="row exports">
            {["versions", "cases", "runs"].map((k) => (
              <a key={k} download href={"/api/comparison/" + k + ".csv"}>
                {k} CSV
              </a>
            ))}
            <button onClick={() => window.print()}>Print / Save PDF</button>
          </div>
        </div>
        <p>
          {data.scope} · {data.runs.length} clips · {total.toLocaleString()}{" "}
          frames · {latest.tp + latest.fn} reference events
        </p>
        <p>
          These selected clips measure agreement with events derived from
          labelled tracks. They cannot establish performance at another site.
        </p>
        <div className="stats">
          {[
            ["Precision", pct(latest.precision)],
            ["Recall", pct(latest.recall)],
            ["F1 score", pct(latest.f1)],
            ["Full run FPS", (total / elapsed).toFixed(2)],
          ].map(([label, value]) => (
            <article key={label}>
              <small>{label}</small>
              <strong>{value}</strong>
            </article>
          ))}
        </div>
        <h3>Versions on the same recordings</h3>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Version",
                  "Precision",
                  "Recall",
                  "F1",
                  "Matched",
                  "Missed",
                  "Extra¹",
                  "Duplicates",
                  "Timing error",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.versions.map((v) => (
                <tr key={v.version}>
                  <th>V{v.version}</th>
                  {[v.precision, v.recall, v.f1].map((x, i) => (
                    <td key={i}>
                      {pct(x)}
                      {x != null && (
                        <meter
                          value={x}
                          min={0}
                          max={1}
                          aria-label={["Precision", "Recall", "F1"][i]}
                        />
                      )}
                    </td>
                  ))}
                  <td>{v.tp}</td>
                  <td>{v.fn}</td>
                  <td>{v.fp}</td>
                  <td>{v.duplicates}</td>
                  <td>{seconds(v.mae_seconds)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <small>
          ¹ Extra observations include duplicates. Timing error is the mean
          absolute difference for matched pairs.
        </small>
      </article>
      <article>
        <h2>Event outcomes · V{latest.version}</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Observation",
                  "Matched",
                  "Missed",
                  "Extra",
                  "Precision",
                  "Recall",
                  "F1",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.kinds.map((k) => (
                <tr key={k.kind}>
                  <th>{k.kind}</th>
                  <td>{k.tp}</td>
                  <td>{k.fn}</td>
                  <td>{k.fp}</td>
                  <td>{pct(k.precision)}</td>
                  <td>{pct(k.recall)}</td>
                  <td>{pct(k.f1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <small>
          A dash means the metric has no denominator. Continuous event streams
          have no defined true-negative count.
        </small>
      </article>
      <article>
        <div className="toolbar">
          <h2>Case review · {rows.length}</h2>
          <div className="row">
            <select
              aria-label="Case recording"
              value={scene}
              onChange={(e) => {
                inspect(undefined);
                select(e.target.value);
              }}
            >
              <option value="">All clips</option>
              {data.runs.map((r) => (
                <option key={r.scene}>{r.scene}</option>
              ))}
            </select>
            <select
              aria-label="Case outcome"
              value={status}
              onChange={(e) => {
                inspect(undefined);
                filter(e.target.value);
              }}
            >
              {[
                "discrepancies",
                "missed",
                "extra",
                "duplicate",
                "matched",
                "all",
              ].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
        </div>
        <p>
          Select a clip name to inspect the reference or observed time. An
          unmatched event alone does not identify the cause. PDF uses this
          selection. CSV includes every case.
        </p>
        {focus && (
          <div className="casePreview">
            <div>
              <h3>
                {focus.scene} / {focus.zone}
              </h3>
              <p>
                {focus.kind} - {focus.status}
              </p>
              <p>
                Reference {seconds(focus.expected)} / Observed{" "}
                {seconds(focus.actual)}
              </p>
              <button onClick={() => inspect(undefined)}>Close clip</button>
            </div>
            {missing ? (
              <p role="alert">
                The original clip is unavailable or its checksum changed.
              </p>
            ) : (
              <video
                aria-label="Benchmark source"
                controls
                preload="metadata"
                key={JSON.stringify(focus)}
                src={
                  "/api/comparison/clip/" +
                  data.runs.findIndex((r) => r.scene === focus.scene)
                }
                onLoadedMetadata={(e) => {
                  e.currentTarget.currentTime =
                    focus.expected ?? focus.actual ?? 0;
                }}
                onError={() => unavailable(true)}
              />
            )}
          </div>
        )}
        {rows.length ? (
          <div className="scroll cases">
            <table>
              <thead>
                <tr>
                  {[
                    "Clip",
                    "Zone",
                    "Event",
                    "Outcome",
                    "Reference",
                    "Observed",
                  ].map((t) => (
                    <th key={t}>{t}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((c, i) => (
                  <tr key={i}>
                    <td>
                      <button
                        className="inspectClip"
                        onClick={() => {
                          unavailable(false);
                          inspect({ ...c });
                        }}
                      >
                        {c.scene}
                      </button>
                    </td>
                    <td>{c.zone}</td>
                    <td>{c.kind}</td>
                    <td className={c.status === "matched" ? "ok" : "check"}>
                      {c.status}
                    </td>
                    <td>{seconds(c.expected)}</td>
                    <td>{seconds(c.actual)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>No cases match these filters.</p>
        )}
      </article>
      <article>
        <h2>End-to-end processing</h2>
        <p>
          Session start to observed completion, including output encoding and
          polling. CPU is the process share of logical CPU capacity. RAM is
          sampled process memory.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Clip",
                  "FPS",
                  "ms/frame",
                  "CPU",
                  "RAM MiB",
                  "Output MiB",
                  "Incidents",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.runs.map((r) => (
                <tr key={r.scene}>
                  <th>{r.scene}</th>
                  <td>
                    {r.full_fps.toFixed(2)}
                    <meter
                      aria-label="Processing FPS"
                      min={0}
                      max={max}
                      value={r.full_fps}
                    />
                  </td>
                  <td>{r.mean_ms.toFixed(1)}</td>
                  <td>{r.cpu_percent.toFixed(1)}%</td>
                  <td>{r.ram.toFixed(1)}</td>
                  <td>{(r.output_bytes / 1048576).toFixed(2)}</td>
                  <td>{r.incidents}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <small>Model SHA-256 · {data.runs[0].model.slice(0, 16)}…</small>
      </article>
    </section>
  );
}
