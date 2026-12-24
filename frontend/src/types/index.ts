export type Point = [number, number];
export type Zone = {
  id?: number;
  name: string;
  kind: string;
  dwell: number;
  points: Point[];
};
export type Source = { id: string; name: string; demo: number };
export type Session = {
  id: string;
  video: string;
  status: string;
  frames: number;
  duration: number | null;
  active_seconds: number | null;
  cpu_percent: number | null;
  output_bytes: number | null;
  seconds: number;
  fps: number | null;
  ram: number | null;
  latency: number | null;
  error: string;
  zones: string;
  model: string;
};
export type Obs = {
  id: number;
  session: string;
  video_name: string;
  track: number | null;
  time: number;
  zone: string;
  kind: string;
  status: string;
  explanation: string;
  demo: number;
  has_clip: number;
};
export type Config = {
  model: string;
  inference_threads: number;
  focus_mode: "off" | "adaptive" | "crop" | "both";
  focus_region: number[];
  resolution: number;
  confidence: number;
  retention_days: number;
  clips: boolean;
  mask: boolean;
  movement: boolean;
  zone_resize_guard: boolean;
};
export type Summary = {
  kinds: { kind: string; count: number }[];
  reviews: { status: string; count: number }[];
};
