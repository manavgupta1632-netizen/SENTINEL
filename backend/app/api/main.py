from contextlib import asynccontextmanager
import json
from uuid import uuid4
from typing import Literal, Annotated
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, Response, Path as Param
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel
from ..database.store import Store
from ..vision.objects import verified, MODEL_SHA, SAMPLE, SAMPLE_SHA
from ..services.scenarios import SCENES
from ..services.output import convert_mpeg
from ..services.video import frames, demo
from ..services.analysis import Worker
from ..services.analytics import analytics
from ..services.reports import (
    comparison,
    report_csv,
    visit_comparison,
    density_comparison,
)
from ..schemas.zone import Zone
from ..core.settings import Config, ROOT

ID = Annotated[str, Param(pattern="^[a-f0-9]{32}$")]


class Review(BaseModel):
    status: Literal["pending", "confirmed", "dismissed", "uncertain"]


class IncidentReview(Review):
    last_event: int


def create(root=ROOT):
    @asynccontextmanager
    async def lifespan(app):
        nonlocal db, worker
        db = Store(root)
        db.purge(db.config().retention_days)
        worker = Worker(db)
        try:
            yield
        finally:
            worker.close()
            db.engine.dispose()

    db = worker = None
    app = FastAPI(title="SENTINEL", version="1.3.1.dev0", lifespan=lifespan)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    @app.middleware("http")
    async def local(request, call_next):
        origin = request.headers.get("origin")
        if (
            origin
            and origin != f"http://{request.headers.get('host')}"
            and origin not in ("http://127.0.0.1:5173", "http://localhost:5173")
        ):
            return Response(status_code=403)
        if request.headers.get("sec-fetch-site") == "cross-site":
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    def one(sql, **kw):
        rows = db.rows(sql, **kw)
        if not rows:
            raise HTTPException(404, "Record not found")
        return rows[0]

    def video(v):
        return one("select * from videos where id=:v", v=v)

    def session(s):
        return one("select * from sessions where id=:s", s=s)

    def file(p):
        if not p.is_file():
            raise HTTPException(404, "Media unavailable")
        return FileResponse(p, media_type="video/mp4")

    @app.get("/api/health")
    def health():
        cfg = db.config()
        return dict(
            version=app.version,
            detector=Path(cfg.model).stem,
            available_models=[
                f"weights/{name}.onnx"
                for name in ("yolox", "yolox_m", "yolo11s", "yolov8s", "yolov8n")
                if (ROOT / "weights" / f"{name}.onnx").is_file()
            ],
            device="CPU",
            ready=(ROOT / cfg.model).is_file(),
            objects=verified(ROOT / cfg.model, MODEL_SHA),
            sample=verified(SAMPLE, SAMPLE_SHA),
            active=worker.current,
        )

    @app.get("/api/storage")
    def storage():
        from shutil import disk_usage

        def size(p):
            try:
                return p.stat().st_size if p.is_file() else 0
            except FileNotFoundError:
                return 0

        return dict(
            uploads=sum(map(size, (root / "uploads").iterdir())),
            outputs=sum(map(size, (root / "evidence").iterdir())),
            database=size(root / "sentinel.db"),
            free=disk_usage(root).free,
        )

    @app.get("/api/config")
    def config():
        return db.config()

    @app.put("/api/config")
    def configure(body: Config):
        path = (ROOT / body.model).resolve()
        if not path.is_relative_to(ROOT / "weights") or path.suffix != ".onnx":
            raise HTTPException(422, "Use a local weights/*.onnx path")
        db.write("update settings set body=:b", b=body.model_dump_json())
        return body

    @app.get("/api/videos")
    def videos():
        return db.rows("select * from videos order by created desc")

    def ingest(upload=None, scenario="grid"):
        v = uuid4().hex
        p = root / "uploads" / (v + ".mp4")
        try:
            if scenario == "knife":
                if not verified(SAMPLE, SAMPLE_SHA) or not verified(
                    ROOT / db.config().model, MODEL_SHA
                ):
                    raise HTTPException(409, "Verified knife sample or model missing")
                from ..services.scenarios import kitchen_sample

                kitchen_sample(p, SAMPLE)
                db.add_video(v, "Demo - Santoku knife (licensed still)", 2, [])
                return video(v)
            if upload:
                name = Path(upload.filename or "").name
                if name == "Camera.frames":
                    from ..services.video import camera

                    try:
                        camera(upload.file, p)
                    except Exception:
                        raise HTTPException(422, "Invalid camera frames")
                    name = "Camera test.mp4"
                elif Path(name).suffix.lower() not in {
                    ".mp4",
                    ".webm",
                    ".avi",
                    ".mov",
                    ".mpg",
                    ".mpeg",
                }:
                    raise HTTPException(415, "Use MP4, MOV, MPEG, AVI or WebM")
                if not p.exists():
                    with p.open("xb") as dest:
                        while chunk := upload.file.read(1048576):
                            if dest.tell() + len(chunk) > 1024**3:
                                raise HTTPException(413, "1 GiB maximum")
                            dest.write(chunk)
                try:
                    if Path(name).suffix.lower() in {".mpg", ".mpeg"}:
                        original = p.with_suffix(".mpg")
                        p.rename(original)
                        # The preview is lossy. The worker must retain the original pixels.
                        convert_mpeg(original, p)
                    next(frames(p))
                except Exception:
                    raise HTTPException(
                        422,
                        "Cannot decode this recording. Check for a truncated file or try H.264 MP4.",
                    )
            else:
                name = "Synthetic - " + SCENES[scenario][0]
                demo(p, scenario)
            db.add_video(
                v, name, 0 if upload else 1, [] if upload else SCENES[scenario][1]
            )
        except Exception:
            p.with_suffix(".mpg").unlink(missing_ok=True)
            p.unlink(missing_ok=True)
            raise
        return video(v)

    @app.post("/api/videos")
    def upload(file: UploadFile):
        return ingest(file)

    @app.post("/api/demo")
    def synthetic(
        scenario: Literal[
            "grid", "movement", "border", "dwell", "fence", "knife"
        ] = "grid",
    ):
        return ingest(scenario=scenario)

    @app.get("/api/videos/{v}/media")
    def source(v: ID):
        row = video(v)
        media = root / "uploads" / (v + ".mp4")
        if not media.is_file():
            raise HTTPException(
                404, "Recording unavailable. Restore or re-upload the video."
            )
        return FileResponse(
            media,
            media_type={
                ".webm": "video/webm",
                ".avi": "video/x-msvideo",
                ".mov": "video/quicktime",
            }.get(Path(row["name"]).suffix.lower(), "video/mp4"),
        )

    @app.delete("/api/videos/{v}")
    def remove(v: ID):
        with worker.lock:
            video(v)
            if worker.current and session(worker.current)["video"] == v:
                raise HTTPException(409, "Stop analysis before deletion")
            db.remove(v)
            return True

    @app.get("/api/videos/{v}/zones")
    def zones(v: ID):
        video(v)
        return db.zones(v)

    def save(v, body, i=None):
        with worker.lock:
            video(v)
            args = dict(v=v, n=body.name, b=body.model_dump_json())
            try:
                if i is None:
                    db.write(
                        "insert into zones(video,name,body) values(:v,:n,:b)", **args
                    )
                else:
                    one("select id from zones where video=:v and id=:i", v=v, i=i)
                    db.write(
                        "update zones set name=:n,body=:b where video=:v and id=:i",
                        i=i,
                        **args,
                    )
            except IntegrityError:
                raise HTTPException(409, "Use a unique region name")
            return db.zones(v)

    @app.post("/api/videos/{v}/zones")
    def add(v: ID, body: Zone):
        return save(v, body)

    @app.put("/api/videos/{v}/zones/{i}")
    def edit(v: ID, i: int, body: Zone):
        return save(v, body, i)

    @app.delete("/api/videos/{v}/zones/{i}")
    def delete(v: ID, i: int):
        db.write("delete from zones where video=:v and id=:i", v=v, i=i)
        return zones(v)

    @app.post("/api/videos/{v}/sessions")
    def start(v: ID, knife_review: bool = False):
        with worker.lock:
            row = video(v)
            suffix = (
                ".mpg"
                if Path(row["name"]).suffix.lower() in {".mpeg", ".mpg"}
                else ".mp4"
            )
            if not (root / "uploads" / (v + suffix)).is_file():
                raise HTTPException(
                    409,
                    "Original recording unavailable. Restore or re-upload the video.",
                )
            try:
                return session(worker.start(v, row["demo"], knife_review))
            except ValueError as ex:
                raise HTTPException(409, str(ex))

    @app.get("/api/sessions")
    def sessions():
        return db.rows("select * from sessions order by created desc")

    @app.get("/api/sessions/{s}")
    def state(s: ID):
        return session(s)

    @app.post("/api/sessions/{s}/{action}")
    def control(s: ID, action: Literal["pause", "resume", "stop"]):
        try:
            worker.control(s, action)
        except ValueError as ex:
            raise HTTPException(409, str(ex))
        return session(s)

    @app.get("/api/sessions/{s}/preview")
    def preview(s: ID):
        if worker.current != s or not worker.preview:
            raise HTTPException(404, "Frame unavailable")
        return Response(worker.preview, media_type="image/jpeg")

    @app.get("/api/sessions/{s}/output")
    def output(s: ID):
        if session(s)["status"] not in ("completed", "stopped"):
            raise HTTPException(409, "Output not ready")
        return file(root / "evidence" / (s + ".mp4"))

    @app.get("/api/incidents")
    def incidents(session: str | None = None, status: str | None = None):
        return db.incidents(session, status)

    @app.put("/api/incidents/{i}")
    def review_incident(i: int, body: IncidentReview):
        try:
            db.review_incident(i, body.last_event, body.status)
        except KeyError:
            raise HTTPException(404, "Incident unavailable")
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        return body

    @app.get("/api/events")
    def events(session: str | None = None, status: str | None = None):
        return db.events(session, status)

    @app.put("/api/events/{i}")
    def review(i: int, body: Review):
        try:
            db.review(i, body.status)
        except KeyError:
            raise HTTPException(404, "Event unavailable")
        return body

    @app.get("/api/events/{i}/evidence")
    def evidence(i: int, clip: bool = False):
        field = "clip" if clip else "jpeg"
        data = one(f"select {field} data from evidence where event=:i", i=i)["data"]
        if not data:
            raise HTTPException(404, "No clip")
        return Response(data, media_type="video/mp4" if clip else "image/jpeg")

    @app.get("/api/analytics")
    def summary(demo: bool = False):
        return analytics(db, demo)

    @app.get("/api/benchmarks/density")
    def density():
        try:
            return density_comparison(root)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise HTTPException(422, "Invalid local recording comparison") from exc

    @app.get("/api/benchmarks/density.csv")
    def density_csv():
        import csv
        import io

        rows = density()
        if not rows:
            raise HTTPException(404, "No local recording comparison")
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        return Response(
            output.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=sentinel-density.csv"
            },
        )

    @app.get("/api/benchmarks/visits")
    def visit_scores():
        try:
            return visit_comparison(root)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise HTTPException(422, "Invalid local visit comparison") from exc

    @app.get("/api/benchmarks")
    def benchmarks():
        """Local, provisional model comparisons. Never expose frame or file data."""
        results = []
        for path in sorted((root / "reports/v13").glob("score-*.json")):
            try:
                row = json.loads(path.read_text(encoding="utf8"))
                if row["independent"] is not False:
                    continue
                for subset in ("development", "validation"):
                    metrics = row[subset]["metrics"]
                    results.append(
                        dict(
                            model=row["model"],
                            confidence=row["confidence"],
                            buffer=row["buffer"],
                            subset=subset,
                            **{
                                k: metrics[k]
                                for k in ("precision", "recall", "f1", "tp", "fn", "fp")
                            },
                        )
                    )
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise HTTPException(422, "Invalid local V1.3 benchmark") from exc
        return results

    @app.get("/api/comparison")
    def development():
        try:
            return comparison(root)
        except (OSError, ValueError, AttributeError):
            raise HTTPException(
                422, "Invalid local comparison. Rebuild the evaluation report."
            )

    @app.get("/api/comparison/clip/{index}")
    def case_clip(index: int):
        import hashlib
        import re

        data = development()
        if not data or not 0 <= index < len(data["runs"]):
            raise HTTPException(404, "Clip unavailable")
        run = data["runs"][index]
        name = run["scene"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise HTTPException(404, "Invalid clip identifier")
        folder = (root / "datasets/cctv/extra").resolve()
        path = (
            folder / (name + (".mp4" if name.endswith("-additional") else "-test.mp4"))
        ).resolve()
        if path.parent != folder or not path.is_file():
            raise HTTPException(404, "Original benchmark clip missing")
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != run["hash"]:
                raise HTTPException(409, "Clip has changed since evaluation")
        return file(path)

    @app.get("/api/comparison/{section}.csv")
    def download(section: Literal["cases", "versions", "runs"]):
        report = development()
        if report is None:
            raise HTTPException(404, "No comparison has been generated")
        return Response(
            report_csv(report, section),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=sentinel-{section}.csv"
            },
        )

    @app.get("/api/evaluations")
    def evaluations():
        return db.rows("select * from evaluations order by created desc")

    if (ROOT / "frontend/dist").exists():
        app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True))
    return app


app = create()
