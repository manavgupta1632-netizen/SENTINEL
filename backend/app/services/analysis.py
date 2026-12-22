from threading import Thread, Event, RLock
from time import perf_counter, process_time
from uuid import uuid4
from hashlib import sha256
import logging
import psutil
from ..core.settings import ROOT
from ..vision.detection import YoloX, Synthetic, draw
from ..vision.objects import KnifeReview, MODEL_SHA
from ..vision.tracking import ByteTracker, Trails
from ..schemas.zone import Zone
from ..rules.engine import Spatial
from .video import frames, duration_hint
from .incidents import IncidentIndex
from .output import Writer
from .evidence import Evidence, jpeg, masked


DEMO_DELAY = 0.08


class Worker:
    def __init__(self, db):
        self.db = db
        self.lock = RLock()
        self.thread = None
        self.current = None
        self.preview = None
        self.go = Event()
        self.stop = Event()

    def busy(self):
        return self.thread and self.thread.is_alive()

    def start(self, v, demo, knife_review=False):
        with self.lock:
            if self.busy():
                raise ValueError("Finish the active analysis first")
            cfg = self.db.config()
            zones = self.db.zones(v)
            s = uuid4().hex
            path = (ROOT / cfg.model).resolve()
            if demo != 1 and (
                not path.is_relative_to(ROOT / "weights") or not path.is_file()
            ):
                raise ValueError("Missing weights. Run python scripts/model.py")
            model = "synthetic" if demo == 1 else sha256(path.read_bytes()).hexdigest()
            cfg.knife_review = knife_review or demo == 2
            if cfg.knife_review and model != MODEL_SHA:
                raise ValueError(
                    "Knife review requires the verified OpenCV Zoo YOLOX checkpoint"
                )
            if demo == 2:
                cfg.resolution = 640
            self.db.start(s, v, model, cfg, zones)
            self.current = s
            self.preview = None
            self.go.set()
            self.stop.clear()
            self.thread = Thread(
                target=self.run, args=(s, v, demo == 1, cfg, zones), daemon=False
            )
            self.thread.start()
            return s

    def control(self, s, action):
        with self.lock:
            if s != self.current or not self.busy() or self.stop.is_set():
                raise ValueError("Session is inactive")
            if action == "pause":
                self.go.clear()
            if action == "resume":
                self.go.set()
            if action == "stop":
                self.stop.set()
                self.go.set()
            self.db.write(
                "update sessions set status=:state where id=:s",
                state={"pause": "paused", "resume": "running", "stop": "stopping"}[
                    action
                ],
                s=s,
            )

    def close(self):
        self.stop.set()
        self.go.set()
        if self.thread:
            self.thread.join()

    def run(self, s, v, demo, cfg, zones):
        dst = self.db.root / "evidence" / (s + ".mp4")
        status = "completed"
        error = None
        began = perf_counter()
        cpu_start = process_time()
        paused = 0.0
        try:
            detector = Synthetic() if demo else YoloX(cfg)
            review = KnifeReview()
            tracker = ByteTracker(cfg.confidence)
            trails = Trails()
            incidents = IncidentIndex()
            engine = Spatial(
                [Zone.model_validate(z) for z in zones], movement=cfg.movement
            )
            ev = Evidence(cfg.clips)
            proc = psutil.Process()
            elapsed = 0
            output = Writer(dst)
            tracks = {}
            peak = 0
            try:
                source = self.db.root / "uploads" / (v + ".mpg")
                if not source.is_file():
                    source = source.with_suffix(".mp4")
                self.db.write(
                    "update sessions set duration=:d where id=:s",
                    d=duration_hint(source),
                    s=s,
                )
                for i, (t, image) in enumerate(frames(source), 1):
                    if not self.go.is_set():
                        wait = perf_counter()
                        self.go.wait()
                        paused += perf_counter() - wait
                    if self.stop.is_set():
                        status = "stopped"
                        break
                    start = perf_counter()
                    h, w = image.shape[:2]
                    people, candidates = (
                        detector.analyze(image, cfg.knife_review, tracking=True)
                        if not demo
                        else (detector.detect(image), [])
                    )
                    boxes = tracker.update(people, w, h, timestamp=t)
                    observations = []
                    engine.expire(t)
                    incidents.expire(engine.states)
                    for b in boxes:
                        trails.push(b, w, h, t)
                        tracks.setdefault(b.id, [t, t])[1] = t
                        observations.extend(engine.update(b.id, t, b.foot(w, h)))
                    rendered = draw(
                        masked(image) if cfg.mask else image,
                        boxes,
                        trails.pixels(w, h, t),
                    )
                    observations.extend(review.update(t, candidates, rendered))
                    ev.push(t, rendered)
                    self.preview = jpeg(rendered)
                    for obs in observations:
                        event = self.db.observe(
                            s,
                            obs,
                            self.preview,
                            ev.clip(),
                            previous=incidents.previous(obs),
                        )
                        incidents.record(obs, event)
                    output.add(t, rendered)
                    elapsed += perf_counter() - start
                    peak = max(peak, proc.memory_info().rss / 1048576)
                    if i % 5 == 1:
                        self.stats(
                            s, i, t, elapsed, peak, perf_counter() - began - paused
                        )
                    if demo:
                        self.stop.wait(DEMO_DELAY)
                if elapsed:
                    self.stats(
                        s,
                        i - (status == "stopped"),
                        t,
                        elapsed,
                        peak,
                        perf_counter() - began - paused,
                    )
                with self.db.engine.begin() as c:
                    if tracks:
                        c.exec_driver_sql(
                            "insert into tracks values(?,?,?,?)",
                            [(s, k, *times) for k, times in tracks.items()],
                        )
            finally:
                output.close()
        except Exception as ex:
            logging.exception("Analysis failed")
            status, error = "failed", str(ex)[:300]
        finally:
            with self.lock:
                if status == "failed":
                    dst.unlink(missing_ok=True)
                wall = max(perf_counter() - began, 1e-6)
                self.db.write(
                    "update sessions set status=:state,error=:err, active_seconds=:active,cpu_percent=:cpu,output_bytes=:size where id=:s",
                    active=wall - paused,
                    cpu=100
                    * (process_time() - cpu_start)
                    / wall
                    / (psutil.cpu_count() or 1),
                    size=dst.stat().st_size if dst.exists() else 0,
                    state=status,
                    err=error,
                    s=s,
                )
                self.current = None

    def stats(self, s, i, t, elapsed, peak, active):
        self.db.write(
            "update sessions set frames=:i,seconds=:t,active_seconds=:active,fps=:fps,latency=:ms,ram=:ram where id=:s",
            s=s,
            i=i,
            t=t,
            active=active,
            fps=i / elapsed,
            ms=1000 * elapsed / i,
            ram=peak,
        )
