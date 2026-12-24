"""Launch the single-process local dashboard from this checkout."""

import os
from pathlib import Path
import uvicorn

if __name__ == "__main__":
    # Only affect this server process. Keep numerical libraries from
    # independently using all laptop cores alongside ONNX Runtime.
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[name] = "1"
    import cv2

    cv2.setNumThreads(1)
    os.chdir(Path(__file__).resolve().parent)
    if not Path("frontend/dist/index.html").is_file():
        raise SystemExit("Build UI first: npm --prefix frontend run build")
    uvicorn.run("backend.app.api.main:app", host="127.0.0.1", port=8000)
