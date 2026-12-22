import { useEffect, useRef, useState } from "react";
export function useCamera(upload: (file: File) => void) {
  const [stream, set] = useState<MediaStream>();
  const stop = useRef<null | (() => void)>(null);
  useEffect(
    () => () => {
      stop.current?.();
    },
    [],
  );
  async function capture() {
    if (stop.current) return stop.current();
    if (
      !confirm(
        "Record an authorized local test scene? Video only, up to 60 seconds. Stop to save for analysis.",
      )
    )
      return;
    const s = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: true,
    });
    const v = document.createElement("video");
    v.muted = true;
    v.srcObject = s;
    try {
      await v.play();
    } catch (e) {
      s.getTracks().forEach((t) => t.stop());
      throw e;
    }
    const c = document.createElement("canvas");
    c.width = Math.min(800, v.videoWidth);
    c.height = Math.round((v.videoHeight * c.width) / v.videoWidth);
    const ctx = c.getContext("2d")!;
    const parts: BlobPart[] = [];
    const start = performance.now();
    function snap() {
      const ms = Math.round(performance.now() - start);
      ctx.drawImage(v, 0, 0, c.width, c.height);
      const bytes = Uint8Array.from(
        atob(c.toDataURL("image/jpeg", 0.82).split(",")[1]),
        (x) => x.charCodeAt(0),
      );
      const head = new DataView(new ArrayBuffer(8));
      head.setUint32(0, ms);
      head.setUint32(4, bytes.length);
      parts.push(head.buffer, bytes);
    }
    const timer = setInterval(snap, 100);
    const limit = setTimeout(() => stop.current?.(), 60000);
    stop.current = () => {
      clearInterval(timer);
      clearTimeout(limit);
      s.getTracks().forEach((t) => t.stop());
      stop.current = null;
      set(undefined);
      upload(new File(parts, "Camera.frames"));
    };
    snap();
    set(s);
  }
  return { stream, capture };
}
