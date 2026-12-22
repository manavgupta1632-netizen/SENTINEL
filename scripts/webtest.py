from tempfile import TemporaryDirectory
from pathlib import Path
from backend.app.api.main import create
import uvicorn
from threading import Timer

with TemporaryDirectory() as directory:
    # Only copy the aggregate development report. Never use the live database.
    from shutil import copyfile

    source = Path("reports/v12/comparison.json")
    if source.exists():
        target = Path(directory) / source
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, target)
        for clip in Path("datasets/cctv/extra").glob("*.mp4"):
            if clip.name.endswith(("-test.mp4", "-additional.mp4")):
                out = Path(directory) / clip
                out.parent.mkdir(parents=True, exist_ok=True)
                copyfile(clip, out)
    app = create(Path(directory))
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=8793, log_level="warning")
    )

    def finish():
        server.should_exit = True

    @app.middleware("http")
    async def teardown(request, call_next):
        if request.url.path == "/__finish" and request.method == "POST":
            from fastapi import Response

            finish()
            return Response()
        return await call_next(request)

    timer = Timer(300, finish)
    timer.daemon = True
    timer.start()
    server.run()
