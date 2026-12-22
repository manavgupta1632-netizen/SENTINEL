# SENTINEL DECISIONS
## Local execution

Use [OpenCV Zoo YOLOX](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox) with [its Apache 2.0 license](https://github.com/opencv/opencv_zoo/blob/main/models/object_detection_yolox/LICENSE). Keep weights separate. scripts/model.py checks the Git LFS SHA-256 before writing. Use [ONNX Runtime CPU](https://onnxruntime.ai/docs/install/) to avoid a CUDA dependency. The static 640 network needs letterboxing. The resolution setting limits source detail before letterboxing.

[Roboflow trackers](https://github.com/roboflow/trackers) provides ByteTrack under Apache 2.0. Python 3.11 satisfies its 3.10 minimum. [Vite](https://vite.dev/guide/) supports Node 24. Use React SVG overlays with normalized coordinates to keep editor and playback geometry aligned. MIT-licensed React, Vite and Recharts, Apache-licensed TypeScript and Playwright. Retain third party notices if redistributing. PyAV wheels may include GPL codecs. Review the actual linked FFmpeg build before redistribution. This repository excludes binaries.
