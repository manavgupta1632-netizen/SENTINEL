import Comparison from "../components/Comparison";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  XAxis,
  YAxis,
  CartesianGrid,
  Cell,
} from "recharts";
import type { Session, Summary, Source } from "../types";
export function Reports({
  summary,
  sessions,
  videos,
  evaluation,
  mode,
  setMode,
  results,
}: {
  summary: Summary;
  sessions: Session[];
  videos: Source[];
  evaluation: boolean;
  mode: boolean;
  setMode: (v: boolean) => void;
  results: { id: number; report: string }[];
}) {
  const runs = sessions.filter((s) =>
    videos.some((v) => v.id === s.video && !!v.demo === mode),
  );
  return (
    <>
      <div className="row">
        <button
          className={!mode ? "chosen" : ""}
          onClick={() => setMode(false)}
        >
          Recordings
        </button>
        <button className={mode ? "chosen" : ""} onClick={() => setMode(true)}>
          Demo sources
        </button>
      </div>
      {!evaluation ? (
        <div className="split">
          {(["kinds", "reviews"] as const).map((key) => (
            <article key={key}>
              <h2>
                {key === "kinds"
                  ? "Observations by type"
                  : "Incident review status"}
              </h2>
              {summary[key].length ? (
                <ResponsiveContainer width="100%" height={265}>
                  <BarChart data={[...summary[key]]}>
                    <CartesianGrid vertical={false} stroke="#263447" />
                    <XAxis
                      dataKey={key === "kinds" ? "kind" : "status"}
                      stroke="#adbbce"
                      fontSize={12}
                    />
                    <YAxis allowDecimals={false} stroke="#adbbce" />
                    <Bar
                      dataKey="count"
                      maxBarSize={55}
                      radius={[5, 5, 0, 0]}
                      label={{ position: "inside", fill: "#09111c" }}
                    >
                      {summary[key].map((_, i) => (
                        <Cell
                          key={i}
                          fill={
                            ["#54dfbb", "#74acff", "#f6c67c", "#b8a4fc"][i % 4]
                          }
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <p>No observations in this collection.</p>
              )}
            </article>
          ))}
        </div>
      ) : (
        <>
          {!mode && <Comparison />}
          <article>
            <h2>Imported test manifests</h2>
            {mode ? (
              <p>
                Synthetic tracks and repeated stills cannot establish model
                accuracy.
              </p>
            ) : results.length ? (
              results.map((r) => (
                <pre key={r.id}>
                  {JSON.stringify(JSON.parse(r.report), null, 2)}
                </pre>
              ))
            ) : (
              <p>
                No labelled comparisons yet. Use the evaluation script with
                authorized held-out scenes to measure precision and recall.
              </p>
            )}
          </article>
        </>
      )}
      <article>
        <h2>Processing runs</h2>
        <p>
          Frame processing excludes decoding and pauses. Worker FPS includes
          startup, decoding and output. RAM is sampled peak process memory.
        </p>
        {runs.length ? (
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Source",
                    "Model",
                    "Status",
                    "Frames",
                    "FPS",
                    "Mean ms",
                    "Worker FPS",
                    "CPU %",
                    "RAM MiB",
                  ].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {runs.map((s) => (
                  <tr key={s.id}>
                    <td>{videos.find((v) => v.id === s.video)?.name}</td>
                    <td>{s.model.slice(0, 10)}</td>
                    <td>{s.status}</td>
                    <td>{s.frames}</td>
                    {[
                      s.fps,
                      s.latency,
                      s.active_seconds ? s.frames / s.active_seconds : null,
                      s.cpu_percent,
                      s.ram,
                    ].map((n, i) => (
                      <td key={i}>{n?.toFixed(1) ?? "—"}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>No runs recorded.</p>
        )}
      </article>
    </>
  );
}
