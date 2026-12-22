import type { Zone, Point } from "../types";
import { useRef } from "react";
export default function Regions({
  zones,
  draft,
  set,
}: {
  zones: Zone[];
  draft?: Zone;
  set?: (z: Zone) => void;
}) {
  const drag = useRef<number | null>(null);
  const anchor = useRef<Point | null>(null);
  function change(e: React.PointerEvent<SVGSVGElement>, i?: number) {
    if (!draft || !set) return;
    const r = e.currentTarget.getBoundingClientRect();
    const clamp = (v: number) => Math.max(0, Math.min(1, v));
    const p: Point = [
      clamp((e.clientX - r.left) / r.width),
      clamp((e.clientY - r.top) / r.height),
    ];
    const points = [...draft.points];
    if (i !== undefined) points[i] = p;
    else if (anchor.current) {
      const [x, y] = anchor.current;
      if (Math.hypot((p[0] - x) * r.width, (p[1] - y) * r.height) < 8) return;
      set({
        ...draft,
        points:
          draft.kind === "line"
            ? [[x, y], p]
            : [[x, y], [p[0], y], p, [x, p[1]]],
      });
      return;
    } else if (
      (draft.kind !== "line" || points.length < 2) &&
      points.length < 100
    ) {
      if (!points.length) anchor.current = p;
      points.push(p);
    }
    set({ ...draft, points });
  }
  return (
    <svg
      className={draft ? "drawing" : "overlay"}
      viewBox="0 0 1000 1000"
      preserveAspectRatio="none"
      onPointerDown={(e) => {
        if (!e.isPrimary || e.button !== 0) return;
        e.currentTarget.setPointerCapture(e.pointerId);
        change(e);
      }}
      onPointerMove={(e) => {
        if (!e.isPrimary) return;
        if (drag.current !== null) change(e, drag.current);
        else if (anchor.current) change(e);
      }}
      onLostPointerCapture={() => {
        drag.current = null;
        anchor.current = null;
      }}
      onPointerUp={() => {
        drag.current = null;
        anchor.current = null;
      }}
      onPointerCancel={() => {
        drag.current = null;
        anchor.current = null;
      }}
    >
      {[
        ...zones.filter((z) => !draft || z.id !== draft.id),
        ...(draft ? [draft] : []),
      ].map((z, k) => {
        const color =
          z.kind === "line"
            ? "#ffc666"
            : z.kind === "fence"
              ? "#bd9bff"
              : "#50ebc6";
        const shape = {
          points: z.points.map(([x, y]) => x * 1000 + "," + y * 1000).join(" "),
          stroke: color,
          strokeWidth: 2,
          vectorEffect: "non-scaling-stroke",
        };
        return (
          <g key={k}>
            {z.kind === "line" ? (
              <polyline {...shape} fill="none" strokeDasharray="8 5" />
            ) : (
              <polygon {...shape} fill={color + "22"} />
            )}
            {z === draft &&
              z.points.map(([x, y], i) => (
                <circle
                  key={i}
                  cx={1000 * x}
                  cy={1000 * y}
                  r={10}
                  fill={color}
                  stroke="#09111c"
                  strokeWidth={3}
                  onPointerDown={(e) => {
                    e.stopPropagation();
                    if (!e.isPrimary || e.button !== 0) return;
                    drag.current = i;
                    e.currentTarget.setPointerCapture(e.pointerId);
                  }}
                />
              ))}
          </g>
        );
      })}
    </svg>
  );
}
