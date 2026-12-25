import { liveFeed } from "./liveFeed";
import Scenarios from "./components/Scenarios";
import Benchmarks, { VisitComparison, DensityComparison } from "./components/Benchmarks";
import { RegionForm } from "./components/RegionForm";
import { EditorVideo } from "./components/EditorVideo";
import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState } from "react";
import {
  ScanEye,
  MonitorPlay,
  Waypoints,
  History,
  ChartColumn,
  FlaskConical,
  Settings,
  Upload,
  Video,
  Play,
  Pause,
  Square,
  Trash2,
  Plus,
  ChevronRight,
  Focus,
  ArrowUpRight,
  ShieldCheck,
} from "lucide-react";
import { api, stamp } from "./services/api";
import { useCamera } from "./hooks/camera";
import Regions from "./components/Regions";
import { lazy, Suspense } from "react";
const Reports = lazy(() =>
  import("./pages/Reports").then((m) => ({ default: m.Reports })),
);
import type { Zone, Source, Session, Obs, Config, Summary } from "./types";
import "./style.css";
const pages = [
  "Monitoring",
  "Zone Editor",
  "Event History",
  "Analytics",
  "Model Evaluation",
  "Settings",
];
const icons = [
  MonitorPlay,
  Waypoints,
  History,
  ChartColumn,
  FlaskConical,
  Settings,
];
const blank = (): Zone => ({ name: "", kind: "zone", points: [], dwell: 3 });
const statuses = ["pending", "confirmed", "dismissed", "uncertain"];
function App() {
  const [page, go] = useState(0),
    [videos, V] = useState<Source[]>([]),
    [v, select] = useState(""),
    [zones, Z] = useState<Zone[]>([]),
    [draft, D] = useState(blank()),
    [events, E] = useState<(Obs & { timeline: Obs[] })[]>([]),
    [sessions, S] = useState<Session[]>([]),
    [selected, pick] = useState(0),
    [filter, F] = useState(""),
    [source, H] = useState(""),
    [error, err] = useState(""),
    [busy, B] = useState(false),
    [ready, R] = useState<boolean>(),
    [detector, setDetector] = useState(""),
    [models, setModels] = useState<string[]>([]),
    [cfg, C] = useState<Config>(),
    [summary, A] = useState<Summary>({ kinds: [], reviews: [] }),
    [mode, M] = useState(false),
    [results, L] = useState([]),
    [saved, save] = useState(false),
    [tick, T] = useState(0),
    [raw, U] = useState(false);
  const [snapshot, showSnapshot] = useState(0);

  const [storage, setStorage] = useState<Record<string, number>>();
  useEffect(() => {
    if (page === 5)
      api("/storage")
        .then(setStorage)
        .catch((e) => err(String(e)));
  }, [page]);
  const input = useRef<HTMLInputElement>(null);
  const vid = videos.find((x) => x.id === v),
    run = sessions.find((x) => x.video === v),
    active = sessions.find((x) =>
      ["running", "paused", "stopping"].includes(x.status),
    ),
    running = !!active && active.video === v;
  const url = "/videos/" + v;
  const latest = useRef(0);
  const sourceLabel = (video: Source) =>
    videos.some((other) => other.id !== video.id && other.name === video.name)
      ? video.name + " · " + video.id.slice(0, 6)
      : video.name;
  const [loaded, load] = useState("");
  const [regionError, setRegionError] = useState("");
  const [retry, retryRegions] = useState(0);
  const changed =
    run &&
    loaded === v &&
    JSON.stringify(JSON.parse(run.zones)) !== JSON.stringify(zones);

  async function refresh() {
    const request = ++latest.current;
    const [vs, ss, es, h] = await Promise.all([
      api<Source[]>("/videos"),
      api("/sessions"),
      api<{ id: number; status: string; timeline: Obs[] }[]>("/incidents"),
      api("/health"),
    ]);
    if (request !== latest.current) return;
    const visible = vs.filter((x) => x.demo !== 2);
    V(visible);
    S(ss);
    E(es.map((group) => ({ ...group.timeline[0], ...group })));
    R(h.ready);
    setDetector(h.detector);
    setModels(h.available_models ?? []);

    select((prev) => {
      const id = prev || sessionStorage.getItem("sentinel.source");
      return (
        visible.find((video) => video.id === id)?.id || visible[0]?.id || ""
      );
    });
    T(Date.now());
  }
  async function act(fn: () => Promise<unknown>) {
    err("");
    B(true);
    try {
      await fn();
      await refresh();
    } catch (e) {
      err(String(e));
    } finally {
      B(false);
    }
  }
  useEffect(() => {
    act(async () => C(await api("/config")));
  }, []);
  useEffect(() => {
    if (!active) return;
    let cancelled = false;
    let timer: number;
    async function poll() {
      try {
        await refresh();
      } catch (e) {
        if (!cancelled) err(String(e));
      } finally {
        if (!cancelled) timer = window.setTimeout(poll, 550);
      }
    }
    timer = window.setTimeout(poll, 550);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [active?.id]);
  useEffect(() => {
    if (v) sessionStorage.setItem("sentinel.source", v);

    load("");
    Z([]);
    D(blank());
    U(false);
  }, [v]);
  useEffect(() => {
    let current = true;
    setRegionError("");
    if (v)
      api(url + "/zones")
        .then((z) => {
          if (current) {
            Z(z);
            load(v);
          }
        })
        .catch((e) => {
          if (current) setRegionError(String(e));
        });
    return () => {
      current = false;
    };
  }, [v, retry]);
  useEffect(() => {
    if (page === 3 || page === 4) {
      api("/analytics?demo=" + mode)
        .then(A)
        .catch((e) => err(String(e)));
      api("/evaluations")
        .then(L)
        .catch((e) => err(String(e)));
    }
  }, [page, mode, events.length]);
  function upload(file?: File, scenario = "grid") {
    act(async () => {
      const data = new FormData();
      if (file) data.append("file", file);
      const item = await api(
        file ? "/videos" : "/demo?scenario=" + scenario,
        "POST",
        file ? data : undefined,
      );
      select(item.id);
    });
  }
  const { stream, capture } = useCamera(upload);
  const list = events.filter((e) =>
    page === 0
      ? e.session === run?.id && e.track !== null
      : (!filter || filter === e.status) &&
        (!source ||
          sessions.some((s) => s.id === e.session && s.video === source)),
  );
  const incident = list.find((x) => x.id === selected) || list[0];
  const event =
    incident?.timeline.find((x) => x.id === snapshot) || incident?.timeline[0];
  const editor = page === 1;
  const output =
    !editor &&
    !raw &&
    !changed &&
    run?.frames &&
    ["completed", "stopped"].includes(run.status);
  const controls = (
    <div className="row">
      <button onClick={() => upload()} disabled={busy}>
        Synthetic demo
      </button>
      <button
        onClick={() => capture().catch((e) => err(String(e)))}
        disabled={busy}
      >
        <Video />
        {stream ? "Finish recording" : "Camera"}
      </button>
      <button
        className="primary"
        onClick={() => input.current?.click()}
        disabled={busy}
      >
        <Upload />
        Upload video
      </button>
    </div>
  );
  const rows = page === 0 ? liveFeed(list) : list;
  const cards = (
    <div className="cards">
      {rows.length ? (
        rows.map((e) => (
          <button
            key={e.id}
            className={
              "card " + (page === 2 && incident.id === e.id ? "chosen" : "")
            }
            onClick={() => {
              pick("groupId" in e ? e.groupId : e.id);
              showSnapshot("groupId" in e ? e.id : 0);
              if (!page) {
                F("");
                H(v);
                go(2);
              }
            }}
          >
            <span className="dot" data-kind={page === 0 ? e.kind : undefined} />
            <div>
              <b>{e.kind}</b>
              {"timeline" in e && (
                <small>
                  {e.timeline.length} observation
                  {e.timeline.length === 1 ? "" : "s"}
                </small>
              )}
              <small>
                {e.zone}
                {e.track !== null ? " #" + e.track : ""}
                {e.demo ? " / Demo" : ""}
              </small>
            </div>
            <div className="right">
              {stamp(e.time)}
              <small>{e.status}</small>
            </div>
          </button>
        ))
      ) : (
        <div className="empty">
          <ShieldCheck />
          <h3>No observations</h3>
          <p>
            {page === 0
              ? run?.status === "completed"
                ? "No events were recorded. The detector can miss people and objects. Review the source video."
                : "New events from this run will appear here."
              : "Try another filter or analyze a recording."}
          </p>
        </div>
      )}
    </div>
  );
  return (
    <>
      <input
        hidden
        type="file"
        accept="video/*,.mpg,.mpeg"
        ref={input}
        onChange={(e) => {
          if (e.target.files?.[0]) upload(e.target.files[0]);
          e.target.value = "";
        }}
      />
      <aside>
        <div className="brand">
          <ScanEye /> SENTINEL
        </div>
        <small>Workspace</small>
        <nav>
          {pages.map((p, i) => {
            const Icon = icons[i];
            return (
              <button
                key={p}
                className={page === i ? "chosen" : ""}
                onClick={() => {
                  go(i);
                  err("");
                }}
              >
                <Icon />
                {p}
              </button>
            );
          })}
        </nav>
        <footer>
          <span className="dot" /> Local workspace
          <small>CPU · Private storage</small>
          <a href="/docs" target="_blank">
            API reference <ArrowUpRight />
          </a>
        </footer>
      </aside>
      <main>
        <header>
          <div>
            <small>Perimeter observation lab</small>
            <h1>{pages[page]}</h1>
          </div>
          {page < 2 ? (
            controls
          ) : (
            <span className="pill">
              {ready
                ? detector + " · CPU"
                : ready === false
                  ? "Model unavailable"
                  : "Connecting…"}
            </span>
          )}
        </header>
        {stream && (
          <article>
            <video
              autoPlay
              muted
              ref={(el) => {
                if (el) el.srcObject = stream;
              }}
            />
            <button onClick={() => capture().catch((e) => err(String(e)))}>
              Stop camera and save
            </button>
          </article>
        )}
        {page === 0 && (
          <Scenarios
            load={(id) => upload(undefined, id)}
            disabled={busy || !!active || !!stream}

            movement={cfg?.movement ?? true}
          />
        )}
        {busy && <progress />}
        {error && (
          <p role="alert">
            {error} <button onClick={() => err("")}>Dismiss</button>
          </p>
        )}
        {page < 2 && (
          <>
            <div className="toolbar">
              <div className="row">
                <select
                  aria-label="Recording"
                  disabled={busy}
                  value={v}
                  onChange={(e) => select(e.target.value)}
                >
                  {!videos.length && <option>No recordings</option>}
                  {videos.map((a) => (
                    <option key={a.id} value={a.id}>
                      {sourceLabel(a)}
                    </option>
                  ))}
                </select>
                {vid && (
                  <button
                    title="Delete recording and all related data"
                    disabled={running}
                    onClick={() => {
                      if (
                        confirm(
                          "Delete this source, runs, reviews and evidence?",
                        )
                      )
                        act(async () => {
                          await api(url, "DELETE");
                          if (source === v) H("");
                          select(videos.find((x) => x.id !== v)?.id || "");
                        });
                    }}
                  >
                    <Trash2 />
                  </button>
                )}
              </div>
              <span className="pill">
                {vid?.demo
                  ? "Synthetic · Mock detections"
                  : ready
                    ? detector + " · CPU"
                    : ready === false
                      ? "Missing weights"
                      : "Connecting…"}
              </span>
            </div>

            {regionError && (
              <p role="alert">
                Could not load regions. {regionError}
                <button onClick={() => retryRegions(n => n + 1)}>Retry regions</button>
              </p>
            )}
            {!editor && changed && (
              <p>
                Regions have changed.{" "}
                {running
                  ? "The active run uses its original regions."
                  : "The preview shows the updated regions. The incident feed still shows the previous run."}{" "}
                Start a new run to apply changes.
              </p>
            )}
            {run?.status === "interrupted" && (
              <p role="alert">
                Analysis was interrupted. Start a new run from the beginning.
                Existing evidence stays in Event History.
              </p>
            )}
            {vid?.demo === 0 && ready === false && (
              <p role="alert">
                Person model unavailable. Check the weights folder and model
                path in Settings.
              </p>
            )}
            {running && run && !editor && (
              <article className="progressBox">
                <div className="toolbar">
                  <strong>
                    {run.status === "paused" ? "Paused" : run.status === "stopping" ? "Stopping" : "Processing"} ·{" "}
                    {run.frames} frames
                    {run.duration != null && run.duration > 0 &&
                      " · " + Math.min(99, Math.floor(100 * run.seconds / run.duration)) + "%"}
                  </strong>
                  {run.duration &&
                  run.seconds > 0 &&
                  run.active_seconds &&
                  run.frames >= 10 &&
                  run.status === "running" &&
                  run.seconds < run.duration ? (
                    <span>
                      About{" "}
                      {Math.ceil(
                        (run.active_seconds * (run.duration - run.seconds)) /
                          run.seconds,
                      )}{" "}
                      s remaining
                    </span>
                  ) : (
                    <span>{stamp(run.seconds)} processed</span>
                  )}
                </div>
                <progress
                  aria-label="Recording progress"
                  max={run.duration || 1}
                  value={run.duration ? Math.min(run.seconds, run.duration * 0.99) : undefined}
                />
              </article>
            )}
            {run?.error && <p role="alert">{run.error}</p>}
            <div className="split">
              <section>
                <article className="screen">
                  <div className="toolbar">
                    <h2>
                      <Focus />
                      {editor
                        ? "Region canvas"
                        : output
                          ? "Annotated output"
                          : running
                            ? "Analysis preview"
                            : "Source preview"}
                    </h2>
                    <span className="state">
                      {editor ? zones.length + " saved" : run?.status || "Idle"}
                    </span>
                  </div>
                  {!vid ? (
                    <div className="grid">
                      <div className="target">
                        <ScanEye />
                      </div>
                      <h2>Choose a recording</h2>
                      <p>
                        Upload authorized footage or explore the synthetic walk.
                      </p>
                      <button onClick={() => upload()} disabled={busy}>
                        <Play />
                        Run demo setup
                      </button>
                    </div>
                  ) : (
                    <div className="stage">
                      {editor ? (
                        <EditorVideo
                          key={v}
                          src={"/api" + url + "/media"}
                          draft={draft}
                          zones={zones}
                          set={busy ? undefined : D}
                        />
                      ) : (
                        <div className="frame">
                          {!editor && running && run?.frames ? (
                            <img
                              alt="Tracked frame"
                              src={
                                "/api/sessions/" + run.id + "/preview?t=" + tick
                              }
                            />
                          ) : (
                            <video
                              key={v + String(output) + page}
                              controls
                              playsInline
                              preload="auto"
                              src={
                                "/api" +
                                (output
                                  ? "/sessions/" + run?.id + "/output"
                                  : url + "/media")
                              }
                              onError={() =>
                                err(
                                  "Browser preview unavailable. Use H.264 MP4 or WebM.",
                                )
                              }
                            />
                          )}
                          <Regions
                            zones={
                              !editor && (running || output) && run
                                ? JSON.parse(run.zones)
                                : zones
                            }
                          />
                        </div>
                      )}
                    </div>
                  )}
                  {!editor ? (
                    <div className="toolbar">
                      <div className="row">
                        <button
                          className="primary"
                          disabled={
                            !vid ||
                            loaded !== v ||
                            !!active ||
                            busy ||
                            (!ready && vid.demo !== 1)
                          }
                          onClick={() =>
                            act(async () => {
                              U(false);
                              await api(
                                url + "/sessions",

                                "POST",
                              );
                            })
                          }
                        >
                          <Play />
                          Start
                        </button>
                        <button
                          disabled={!running || busy || active?.status === "stopping"}
                          onClick={() =>
                            act(() =>
                              api(
                                "/sessions/" +
                                  run?.id +
                                  "/" +
                                  (run?.status === "paused"
                                    ? "resume"
                                    : "pause"),
                                "POST",
                              ),
                            )
                          }
                        >
                          <Pause />
                          {run?.status === "paused" ? "Resume" : "Pause"}
                        </button>
                        <button
                          disabled={!running || busy || active?.status === "stopping"}
                          onClick={() =>
                            act(() =>
                              api("/sessions/" + run?.id + "/stop", "POST"),
                            )
                          }
                        >
                          <Square />
                          Stop
                        </button>
                      </div>
                      {run?.frames &&
                      !changed &&
                      ["completed", "stopped"].includes(run.status) ? (
                        <button onClick={() => U(!raw)}>
                          {raw ? "Show output" : "Show source"}
                        </button>
                      ) : (
                        <span>{stamp(run?.seconds || 0)}</span>
                      )}
                    </div>
                  ) : (
                    <p>
                      Click to add vertices or drag to draw a rectangle or line.
                      Drag a handle to adjust.
                    </p>
                  )}
                </article>
                {!editor && (
                  <div className="stats">
                    {[
                      ["Frames", run?.frames],
                      ["Processing FPS", run?.fps?.toFixed(1)],
                      ["Mean CPU", run?.cpu_percent == null ? null : run.cpu_percent.toFixed(1) + "%"],
                      ["Peak RAM", run?.ram == null ? null : Math.round(run.ram) + " MiB"],
                      ["Mean frame time", run?.latency == null ? null : Math.round(run.latency) + " ms"],
                      ["Active time", run?.active_seconds == null ? null : stamp(run.active_seconds)],
                      [
                        "Tracks in events",
                        new Set(
                          list
                            .filter((e) => e.track !== null)
                            .map((e) => e.track),
                        ).size,
                      ],
                      [
                        "Pending review",
                        list.filter((e) => e.status === "pending").length,
                      ],
                    ].map(([name, n]) => (
                      <article key={name}>
                        <small>{name}</small>
                        <strong>{run ? (n ?? "—") : "—"}</strong>
                      </article>
                    ))}
                  </div>
                )}
                <article>
                  <div className="toolbar">
                    <h2>Saved regions</h2>
                    <button
                      onClick={() => {
                        D(blank());
                        go(1);
                      }}
                    >
                      <Plus />
                      {editor ? "New region" : "Edit zones"}
                    </button>
                  </div>
                  {zones.length ? (
                    zones.map((z) => (
                      <div className="toolbar" key={z.id}>
                        <span>
                          {z.name} · {z.kind}{" "}
                          {z.kind !== "line" && "· " + z.dwell + "s"}
                        </span>
                        <div className="row">
                          <button
                            onClick={() => {
                              D(z);
                              go(1);
                            }}
                          >
                            Edit
                          </button>
                          <button
                            title="Delete region"
                            disabled={busy}
                            onClick={() =>
                              act(async () => {
                                Z(await api(url + "/zones/" + z.id, "DELETE"));
                                U(true);
                                if (draft.id === z.id) D(blank());
                              })
                            }
                          >
                            <Trash2 />
                          </button>
                        </div>
                      </div>
                    ))
                  ) : (
                    <p>
                      Add a polygon or line to observe entries, exits and
                      crossings.
                    </p>
                  )}
                </article>
              </section>
              {editor ? (
                <RegionForm
                  key={v}
                  draft={draft}
                  change={D}
                  zones={zones}
                  url={vid ? url : ""}
                  commit={(next) => {
                    Z(next);
                    U(true);
                  }}
                  back={() => go(0)}
                  busy={busy || (!!vid && loaded !== v)}
                  lock={B}
                />
              ) : (
                <article>
                  <div className="toolbar">
                    <h2>Incident feed</h2>
                    <span className="pill">{rows.length}</span>
                  </div>
                  {cards}
                  <button
                    onClick={() => {
                      H(v);
                      F("");
                      go(2);
                    }}
                  >
                    Review history <ChevronRight />
                  </button>
                </article>
              )}
            </div>
          </>
        )}
        {page === 2 && (
          <>
            <div className="row">
              <select
                aria-label="Review status"
                value={filter}
                onChange={(e) => F(e.target.value)}
              >
                <option value="">All decisions</option>
                {statuses.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
              <select
                aria-label="Event recording"
                value={source}
                onChange={(e) => H(e.target.value)}
              >
                <option value="">All recordings</option>
                {videos.map((x) => (
                  <option value={x.id} key={x.id}>
                    {sourceLabel(x)}
                  </option>
                ))}
              </select>
            </div>
            <div className="split reverse">
              <article>
                <h2>Observations · {list.length}</h2>
                {cards}
              </article>
              <article>
                {event ? (
                  <>
                    <h2>
                      {event.kind} · {event.zone}
                    </h2>
                    <p>
                      {event.video_name} · {stamp(event.time)} · Run{" "}
                      {event.session.slice(0, 7)}
                    </p>
                    <img
                      key={event.id}
                      onError={() =>
                        err(
                          "The evidence snapshot could not be loaded. Refresh the incident and check the local database before reviewing.",
                        )
                      }
                      alt="Evidence snapshot"
                      src={"/api/events/" + event.id + "/evidence"}
                    />
                    {!!event.has_clip && (
                      <video
                        controls
                        src={"/api/events/" + event.id + "/evidence?clip=true"}
                      />
                    )}
                    <p>{event.explanation}</p>
                    <h3>Incident timeline</h3>
                    <div className="timeline" aria-label="Incident timeline">
                      {incident.timeline.map((item) => (
                        <button
                          key={item.id}
                          aria-pressed={item.id === event.id}
                          onClick={() => showSnapshot(item.id)}
                        >
                          <time>{stamp(item.time)}</time>
                          <strong>{item.kind}</strong>
                          <small>
                            {item.track === null ? "" : "#" + item.track} ·{" "}
                            {item.status}
                          </small>
                        </button>
                      ))}
                    </div>
                    <h3>Review entire incident</h3>
                    <div className="row">
                      {statuses.map((s) => (
                        <button
                          key={s}
                          className={s === incident.status ? "chosen" : ""}
                          onClick={() =>
                            act(() =>
                              api("/incidents/" + incident.id, "PUT", {
                                status: s,
                                last_event:
                                  incident.timeline[
                                    incident.timeline.length - 1
                                  ].id,
                              }),
                            )
                          }
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  </>
                ) : (
                  <p>Select an observation to inspect evidence.</p>
                )}
              </article>
            </div>
          </>
        )}
        {page === 4 && <DensityComparison />}
        {page === 4 && <Benchmarks />}
        {page === 4 && <VisitComparison />}
        {(page === 3 || page === 4) && (
          <Suspense fallback={<progress />}>
            <Reports
              {...{
                summary,
                sessions,
                videos,
                evaluation: page === 4,
                mode,
                setMode: M,
                results,
              }}
            />
          </Suspense>
        )}
        {page === 5 && cfg && (
          <div className="split">
            <article className="form" onChange={() => save(false)}>
              <h2>Analysis defaults</h2>
              <datalist id="local-models">
                {models.map((path) => (
                  <option key={path} value={path} />
                ))}
              </datalist>
              <label>
                CPU inference threads
                <select
                  value={cfg.inference_threads}
                  onChange={(e) =>
                    C({ ...cfg, inference_threads: Number(e.target.value) })
                  }
                >
                  <option value={1}>1 · Lowest CPU use</option>
                  <option value={2}>2 · Laptop default</option>
                  <option value={3}>3 · Higher CPU use</option>
                  <option value={4}>4 · Original setting</option>
                </select>
              </label>
              <p>
                Applies to the next analysis. Video decoding and encoding use
                separate threads.
              </p>
              {(
                ["model", "confidence", "resolution", "retention_days"] as const
              ).map((k, i) => (
                <label key={k}>
                  {
                    [
                      "Local model path",
                      "Minimum confidence (0.1–1)",
                      "Processing resolution (160–640)",
                      "Retention days · purged at startup",
                    ][i]
                  }
                  <input
                    type={i ? "number" : "text"}
                    list={i ? undefined : "local-models"}
                    step="any"
                    value={cfg[k]}
                    onChange={(e) =>
                      C({ ...cfg, [k]: i ? +e.target.value : e.target.value })
                    }
                  />
                </label>
              ))}
              <label>
                Small-person detection · experimental
                <select
                  value={cfg.focus_mode}
                  onChange={(e) =>
                    C({ ...cfg, focus_mode: e.target.value as typeof cfg.focus_mode })
                  }
                >
                  <option value="off">Off · standard tracking</option>
                  <option value="adaptive">Adaptive confidence</option>
                  <option value="crop">Selective crop</option>
                  <option value="both">Crop and adaptive confidence</option>
                </select>
              </label>
              {cfg.focus_mode !== "off" && (
                <>
                  <p>
                    These settings apply to all recordings. Use a fixed camera.
                      Amber boxes marked ? are unassigned detections. They
                      cannot trigger alerts until assigned to a track.
                    Cropping adds up to five model passes per video second.
                  </p>
                  <p>
                    Focus rectangle in percentages from the top left. Set the
                    right and bottom edges at least 5 percentage points beyond
                    the left and top edges.
                  </p>
                  {["Left", "Top", "Right", "Bottom"].map((label, i) => (
                    <label key={label}>
                      {label} edge (%)
                      <input
                        type="number"
                        min={0}
                        max={100}
                        value={Math.round(cfg.focus_region[i] * 100)}
                        onChange={(e) => {
                          const focus_region = [...cfg.focus_region];
                          focus_region[i] = Number(e.target.value) / 100;
                          C({ ...cfg, focus_region });
                        }}
                      />
                    </label>
                  ))}
                </>
              )}
              {(["clips", "mask", "movement", "zone_resize_guard"] as const).map((k, i) => (
                <label key={k}>
                  <input
                    type="checkbox"
                    checked={cfg[k]}
                    onChange={() => C({ ...cfg, [k]: !cfg[k] })}
                  />
                  {
                    [
                      "Store short evidence clips",
                      "Pixelate derived video and snapshots",
                      "Observe turns, repeat visits and stationary periods in restricted zones",
                      "Experimental zone filter · delay ambiguous transitions when a box changes width. May miss real crossings.",
                    ][i]
                  }
                </label>
              ))}
              <button
                className="primary"
                onClick={() =>
                  act(async () => {
                    C(await api("/config", "PUT", cfg));
                    save(true);
                  })
                }
              >
                Save settings
              </button>
              {saved && <p>Saved for future runs.</p>}
            </article>
            <article>
              <h2>Local storage</h2>
              {storage ? (
                <dl className="usage">
                  {Object.entries({
                    uploads: "Source files",
                    outputs: "Output videos",
                    database: "Database and snapshots",
                    free: "Drive space available",
                  }).map(([key, title]) => (
                    <div key={key}>
                      <dt>{title}</dt>
                      <dd>
                        {(storage[key] / 1048576).toLocaleString(undefined, {
                          maximumFractionDigits: 1,
                        })}{" "}
                        MiB
                      </dd>
                    </div>
                  ))}
                </dl>
              ) : (
                <p>Checking storage…</p>
              )}
              <h2>Fixed-camera analysis</h2>
              <p>
                Person · {detector} {ready ? "available" : "missing"}
              </p>
              <p>
                Use fixed-camera footage. Fence observations describe region
                occupancy only.
              </p>

              <p>
                Original recordings stay local and unmasked. Delete a recording
                to remove its derived data.
              </p>
            </article>
          </div>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
