import type { Obs } from "./types";

export function liveFeed(groups: (Obs & { timeline: Obs[] })[]) {
  const exited = new Set<string>();
  const rows = groups.flatMap(({ id, status, timeline }) => {
    // A repeat visit annotates the entry at the same instant.
    const entries = new Set(
      timeline.filter((o) => o.kind === "entry").map((o) => o.time),
    );
    const repeats = new Set(
      timeline.filter((o) => o.kind === "repeat visit").map((o) => o.time),
    );
    return timeline
      .filter((o) => o.kind !== "repeat visit" || !entries.has(o.time))
      .map((o) => ({
        ...o,
        status,
        groupId: id,
        repeat: repeats.has(o.time),
      }));
  });
  rows.sort((a, b) => a.time - b.time || a.id - b.id);
  for (const row of rows) {
    const key = JSON.stringify([row.session, row.track, row.zone]);
    if (row.kind === "exit") exited.add(key);
    if (row.kind === "entry" && (exited.delete(key) || row.repeat))
      row.kind = "re-entry";
  }
  return rows;
}
