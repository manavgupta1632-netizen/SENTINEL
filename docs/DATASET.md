# SENTINEL DATASET

## Independent fixed-camera recordings

Credit MOTChallenge and the original contributors listed in the [MOT17 archive](https://motchallenge.net/data/MOT17/) and [MOT20 archive](https://motchallenge.net/data/MOT20/). Both archives list [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). These noncommercial academic checks use the raw sequence videos and original trajectory labels. No distribution of recordings, labels or derived frames is included.

| Local file under datasets/holdout13 | Official source | Preview |
|---|---|---|
| MOT17-09.mp4 | [Pedestrian street](https://motchallenge.net/sequenceVideos/MOT17-09-FRCNN-raw.mp4) | 960 × 540, 30 Hz |
| MOT20-01.mp4 | [Train station](https://motchallenge.net/sequenceVideos/MOT20-01-raw.mp4) | 960 × 540, 25 Hz |
| MOT20-03.mp4 | [Stadium exit](https://motchallenge.net/sequenceVideos/MOT20-03-raw.mp4) | 586 × 440, 25 Hz |
| MOT20-02.mp4 | [Follow-up recording 02](https://motchallenge.net/sequenceVideos/MOT20-02-raw.mp4) | 25 Hz |
| MOT20-05.mp4 | [Follow-up recording 05](https://motchallenge.net/sequenceVideos/MOT20-05-raw.mp4) | 25 Hz |
| MOT20Labels.zip | [MOT20 labels](https://motchallenge.net/data/MOT20Labels.zip) | Original resolution |

Reuse datasets/mot17/MOT17Labels.zip for MOT17-09. Checksums of the downloaded files are pinned in scripts/holdout_labels13.py. The [original three](HOLDOUT13.md) and [two further recordings](FOLLOWUP13.md) are reserved for evaluation. All five have been seen and must be excluded from the final release test.

## MOT17 external development check

The [MOTChallenge archive](https://motchallenge.net/data/MOT17/) provides separate pedestrian labels, raw videos and annotated previews. Use only the raw videos for inference. Retain these research materials locally and check original terms before reuse. They remain excluded from Git. No training or cloud service is involved.

| Source | Local file in datasets/mot17 |
|---|---|
| [Training labels](https://motchallenge.net/data/MOT17Labels.zip) | MOT17Labels.zip |
| [Square](https://motchallenge.net/sequenceVideos/MOT17-02-FRCNN-raw.mp4) | 02.mp4 |
| [Night street](https://motchallenge.net/sequenceVideos/MOT17-04-FRCNN-raw.mp4) | 04.mp4 |

Run `python -m scripts.mot13` from the project environment. It verifies SHA-256 hashes before reading the first 90 frames of each video at 30 Hz. Preview dimensions are 960 × 540. Convert one-based 1920 × 1080 annotations to zero-based coordinates, divide by two and clip partial boxes. Keep active class 1 annotations, including occluded people. All person predictions count, including predictions on distractors. This is a local diagnostic, not an official MOTChallenge score.

The midpoint vertical line and central 40% strip with a two-second dwell threshold were fixed before the runs. The same spatial rules run on annotated box bases and predicted tracks. These derived events do not qualify as independently reviewed event labels. Exclude these clips and derivatives from final testing.

## Local V1.3 comparison

Credit the EC Funded CAVIAR project/IST 2001 37540. [Source and terms](https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/). The added Browse3 clip uses the first 120 decoded frames of a 1,600,000-byte MPEG prefix and br3gt.xml. The other validation windows use frames 0–119 of Walk3 and Meet_WalkTogether1. The 360 frames add 14.4 seconds at the annotated 25 Hz grid. They share a lobby with development scenes. Rectangles, a line and rules applied to labelled positions yield four reference events, including no events for Meet_WalkTogether1. These are derived labels. No person model was trained on these recordings. Keep the original files, derivatives and XML outside Git.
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

## MOT15 fixed-view development check

Two new sequences from the [MOT15 archive](https://motchallenge.net/data/MOT15/) credited to Geiger et al. (KITTI) and Andriluka et al. (TUD-Stadtmitte). Use only the raw previews for inference. Keep downloads and frames local. Check original contributor terms before any redistribution. These sequences are now development material. Possible pretraining overlap is unknown. The annotations describe boxes rather than independently reviewed event intervals.

Place these official files under datasets/mot15 using the local names below. SHA-256 values in scripts/mot15_review.py identify the downloaded versions.

- [MOT15Labels.zip](https://motchallenge.net/data/MOT15Labels.zip)
- [KITTI-17.mp4](https://motchallenge.net/sequenceVideos/KITTI-17-raw.mp4)
- [TUD-Stadtmitte.mp4](https://motchallenge.net/sequenceVideos/TUD-Stadtmitte-raw.mp4)

Run python -m scripts.mot15_review to check input hashes, frame counts and timestamps and create local label sheets. Inspect reports/v13/mot15/*.jpg, then run python -m scripts.mot15_review --score for recall.json. Use the existing YOLOX-S ONNX file. The KITTI preview is 612 by 184, mapped separately on each axis from 1224 by 370. TUD is 640 by 480. Sizes use scaled annotation height before clipping, so truncated boxes can extend outside the image.
