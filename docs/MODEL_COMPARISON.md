# CPU comparison

See the [V1.1 reliability report](RELIABILITY.md) for the current measurements, scope and outstanding checks. Earlier checkpoints below describe the version tested at the time.


One OpenCV basketball still repeated as twelve encoded frames. Both configurations used identical frames, four ONNX intra-op threads, person confidence 0.45, NMS IoU 0.45 and a static 640×640 network. The shorter input was padded. See reports/smoke.json for this local run.

| Source long edge | Frames | Box count | FPS | Mean ms/frame | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|
| 480 | 12 | 24 | 5.17 | 193.47 | 320.17 |
| 640 | 12 | 24 | 6.10 | 164.02 | 320.21 |

Run `python -m scripts.evaluate` from the activated project environment after fetching the sample. Measurement includes decoding, inference, association, rule evaluation and process sampling. It excludes model initialization, UI, evidence and output encode. RSS is the process high-water sample during each run. Hardware and warm caches affect measurements. No GPU counters apply.

One ordered pass cannot establish a speed advantage. There are no independent annotations. Counts are model outputs. Person precision, recall, mAP, ID switches, timing error and event accuracy remain unmeasured on real recordings.
