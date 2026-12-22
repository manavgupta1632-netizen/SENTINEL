from tempfile import TemporaryDirectory
from pathlib import Path
from backend.app.api.main import create
import uvicorn
from threading import Timer

with TemporaryDirectory() as directory:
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
