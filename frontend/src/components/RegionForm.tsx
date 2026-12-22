import { useState } from "react";
import type { Zone } from "../types";
import { ChevronRight } from "lucide-react";
import { api } from "../services/api";

export function RegionForm({
  draft,
  change,
  zones,
  url,
  commit,
  back,
  busy,
  lock,
}: {
  draft: Zone;
  change: (z: Zone) => void;
  zones: Zone[];
  url: string;
  commit: (z: Zone[]) => void;
  back: () => void;
  busy: boolean;
  lock: (value: boolean) => void;
}) {
  const [feedback, show] = useState<{
    message: string;
    failed: boolean;
    forDraft: Zone;
  }>();
  const [saving, setSaving] = useState(false);
  const line = draft.kind === "line";
  const prefix = line ? "Line" : draft.kind === "fence" ? "Fence" : "Zone";
  let n = 1;
  while (zones.some((z) => z.name === prefix + " " + n)) n++;
  const fallback = prefix + " " + n;
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy || saving) return;
    const fail = (message: string) =>
      show({ message, failed: true, forDraft: draft });
    if (!url)
      return fail("Select or upload a recording before saving a region.");
    if (line && draft.points.length !== 2)
      return fail("Select two endpoints on the video to save a line.");
    if (!line && draft.points.length < 3)
      return fail(
        "Select at least three points on the video to save a polygon.",
      );
    if (!line && !(draft.dwell >= 0.1 && draft.dwell <= 86400))
      return fail("Enter a dwell time between 0.1 and 86400 seconds.");
    const name = draft.name.trim() || fallback;
    if (zones.some((z) => z.id !== draft.id && z.name === name))
      return fail("Use a unique region name for this recording.");
    setSaving(true);
    lock(true);
    try {
      const result = await api<Zone[]>(
        url + "/zones" + (draft.id ? "/" + draft.id : ""),
        draft.id ? "PUT" : "POST",
        { ...draft, name, dwell: line ? 3 : draft.dwell },
      );
      commit(result);
      const next = { name: "", kind: "zone", points: [], dwell: 3 };
      change(next);
      show({
        message:
          name +
          (draft.id ? " updated." : " saved.") +
          " Start a new run to apply it.",
        failed: false,
        forDraft: next,
      });
    } catch (error) {
      fail(
        error instanceof Error
          ? error.message
          : "Could not save. Please retry.",
      );
    } finally {
      setSaving(false);
      lock(false);
    }
  }
  return (
    <article>
      <form className="form" noValidate onSubmit={submit}>
        <h2>{draft.id ? "Edit region" : "New region"}</h2>
        <label>
          Name
          <input
            maxLength={50}
            disabled={saving}
            value={draft.name}
            placeholder={fallback}
            onChange={(e) => change({ ...draft, name: e.target.value })}
          />
        </label>
        <small>Leave blank to use {fallback}.</small>
        <label>
          Geometry
          <select
            disabled={saving}
            value={draft.kind}
            onChange={(e) =>
              change({
                ...draft,
                kind: e.target.value,
                points: line || e.target.value === "line" ? [] : draft.points,
              })
            }
          >
            <option value="zone">Restricted polygon</option>
            <option value="line">Virtual line</option>
            <option value="fence">Simulated fence</option>
          </select>
        </label>
        {!line && (
          <label>
            Dwell threshold (s)
            <input
              disabled={saving}
              type="number"
              step=".1"
              min=".1"
              max="86400"
              value={draft.dwell || ""}
              onChange={(e) => change({ ...draft, dwell: +e.target.value })}
            />
          </label>
        )}
        <small>
          {draft.points.length} vertices ·{" "}
          {line ? "Select two endpoints" : "At least three required"}
        </small>
        <div className="row">
          <button
            type="button"
            disabled={saving || !draft.points.length}
            onClick={() =>
              change({ ...draft, points: draft.points.slice(0, -1) })
            }
          >
            Undo
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={() => change({ ...draft, points: [] })}
          >
            Clear
          </button>
        </div>
        <button className="primary" disabled={busy || saving}>
          {saving ? "Saving…" : "Save region"}
        </button>
        {feedback?.forDraft === draft && (
          <p role={feedback.failed ? "alert" : "status"}>{feedback.message}</p>
        )}
        <button type="button" onClick={back}>
          Back to monitoring <ChevronRight />
        </button>
      </form>
    </article>
  );
}
