import { useRef, useState } from "react";
import { stamp } from "../services/api";
import Regions from "./Regions";
import type { Zone } from "../types";

export function EditorVideo({
  src,
  zones,
  draft,
  set,
}: {
  src: string;
  zones: Zone[];
  draft: Zone;
  set?: (z: Zone) => void;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  const [playing, play] = useState(false);
  const [duration, length] = useState(0);
  const [position, time] = useState(0);
  const [failed, fail] = useState(false);
  return (
    <>
      <div className="frame">
        <video
          ref={ref}
          src={src}
          preload="auto"
          playsInline
          muted
          onLoadedMetadata={(e) => length(e.currentTarget.duration)}
          onPlay={() => play(true)}
          onPause={() => play(false)}
          onTimeUpdate={(e) => time(e.currentTarget.currentTime)}
          onError={() => fail(true)}
        />
        {!failed && <Regions zones={zones} draft={draft} set={set} />}
      </div>
      {failed ? (
        <p role="alert">
          Preview unavailable. Use an H.264 MP4 or WebM recording.
        </p>
      ) : (
        <div className="row editor-controls">
          <button
            onClick={() =>
              playing
                ? ref.current?.pause()
                : ref.current?.play().catch(() => fail(true))
            }
          >
            {playing ? "Pause video" : "Play video"}
          </button>
          <input
            type="range"
            aria-label="Video position"
            min={0}
            max={Number.isFinite(duration) ? duration : 0}
            step={0.01}
            value={position}
            onChange={(e) => {
              if (ref.current) {
                ref.current.currentTime = +e.target.value;
                time(+e.target.value);
              }
            }}
          />
          <span>{stamp(position)}</span>
        </div>
      )}
    </>
  );
}
