# SENTINEL DATASET
The built-in ten-second grid sequence has 100 frames at 10 Hz. A single rectangle follows a deterministic horizontal path. The grid and four movement presets use simulated detections. The kitchen sample uses real inference. It exercises event rules, timing and review. It cannot estimate person accuracy.

Optional smoke fixture from [OpenCV samples](https://github.com/opencv/opencv/blob/4.x/samples/data/basketball1.png) is a single unlabelled basketball image, kept locally for a detector sanity check. Never count repeated frames as independent validation observations. No private footage or benchmark annotations were supplied.

## Object module

The verified [OpenCV Zoo class list](https://github.com/opencv/opencv_zoo/blob/main/models/object_detection_yolox/demo.py) supplies person (zero-based 0) and knife (43). Experimental knife review is opt-in per uploaded recording or selected explicitly via the kitchen demo. The separate specialist manifest remains disabled. No firearm class is used. The model score is uncalibrated and cannot establish possession or intent.

The demo uses [Santoku knife](https://commons.wikimedia.org/wiki/File:Santoku_knife.jpg) by Plonk420, [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/). The local demo repeats the image in an H.264 video at 4 Hz for three seconds. Keep the attribution with visual derivatives, including annotations, and distribute them under the same terms. Reproduce with `python -m scripts.sample` from the activated environment. SHA-256 is 74e9e0056691901f53b5b6675394d54880f555ef316925d5d94f7f47fe2a176f.

A separate raw-image check used [Chef's knife](https://commons.wikimedia.org/wiki/File:Chef%27s_knife.jpg) by ProjectManhattan, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The image was resized and padded for inference. It is excluded from Git. SHA-256 is d94bb9bed4d3ae2a27b75fd6b299b0ff433dc53ca3ae0daaffd99067b878d678.

Ordinary negative-control examples should include phones, umbrellas, tools and bottles under varied illumination. The confusion fixture deliberately injects one mock alert on a phone and none on umbrella or bottle. It tests accounting only. No observed real false-positive examples are available. Require a model card, file hash, explicit class map, license, dataset rights and human annotations before integrating any adapter.

## Recreate the optional smoke input

From the project root in PowerShell use

```powershell
curl.exe -fL https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/basketball1.png -o datasets/basketball1.png
Get-FileHash datasets/basketball1.png
```

On Linux use curl instead of curl.exe and sha256sum instead of Get-FileHash. The observed SHA-256 is ba06f6701f7260998b430c39b6557f775497e6ce7b1a74f0b7ea6af371bf54a6. Inspect changes before use. The source repository has an Apache 2.0 license. No separate rights to redistribute images of people are assumed. Keep the fixture out of Git.

For private data record permission scope, capture date, scene ID, duration, camera position, frame rate, resolution, annotation method, reviewer disagreements and removal date in a private inventory. Keep all related frames and repeated takes in one split. Do not store names or identity templates.
See [CCTV sources, attribution and results](CCTV_TESTS.md) for CAVIAR excerpts and the DaSCI development sample.
