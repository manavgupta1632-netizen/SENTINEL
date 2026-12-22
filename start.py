"""Launch the single-process local dashboard from this checkout."""

import os
from pathlib import Path
import uvicorn

if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    if not Path("frontend/dist/index.html").is_file():
        raise SystemExit("Build UI first: npm --prefix frontend run build")
    uvicorn.run("backend.app.api.main:app", host="127.0.0.1", port=8000)
