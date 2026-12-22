# SENTINEL · Real recording checks

## Scope and sources

The EC Funded CAVIAR project/IST 2001 37540 published [surveillance recordings and hand-labelled tracks](https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/) under CC BY-SA. These are research scenes in a lobby and a shopping centre. The virtual boundary, fence strip, reading area and restricted polygons are local test geometry. They do not document trespassing, physical fence contact or intent. Preserve attribution and share-alike terms for distributed derivatives.

The [DaSCI OD-WeaponDetection research collection](https://github.com/ari-dasci/OD-WeaponDetection/tree/master/Knife_detection) supplied 19 labelled knife examples. The [repository](https://github.com/ari-dasci/OD-WeaponDetection#license) states CC BY-SA 4.0 in its README. These separate images include training-video frames. No continuous knife CCTV sequence was verified. The [ACF paper](https://www.mdpi.com/1424-8220/22/19/7158) describes a suitable staged dataset but its linked GitHub repository returned HTTP 404. No private recordings were uploaded.

## Results

Times are seconds from the start of each excerpt. The same event logic was applied to the bottom centres of human-labelled boxes and separately to YOLOX and ByteTrack output. Reference times therefore check detection and tracking against manually labelled positions. The dataset does not independently label these custom events. Excerpts and zones were selected for development and debugging. These results cannot estimate deployment accuracy.

| Source and interval | Reference | Final observations |
|---|---|---|
| Walk1, frames 48–92 | Line crossing 1.08 | Crossing 1.00 |
| Browse2, frames 50–104 | Simulated fence entry 0.68 and exit 1.52 | Entry 0.68 and exit 1.36 |
| Browse2, original MPEG segment from byte 6000000 | Presence 3.00 and stationary 3.36 | Presence 3.20 and stationary 3.40 |
| Browse2Stop, MP4 re-encode of the first 160 frames of that segment | Same two observations | Both missed |
| OneLeaveShopReenter1front, frames 85–334 | Restricted entry 1.96, exit 5.36, re-entry and repeat visit 8.36 | Entry 1.92, exit 5.40, re-entry and repeat visit 8.36 |
| Same shop excerpt, separate dwell zone | Entry 1.16, presence 4.16 | Entry 1.08, presence 4.08 |

The original MPEG segment decodes 171 frames. The same two events also occurred when limiting it to the first 160 decoded frames. Its annotation alignment uses the first decodable timestamp of 21.3597 s, the source's initial timing offset of 0.2397 s and 25 Hz. The comparison tests repeat visits. Repeated direction reversals remain covered by deterministic fixtures only.

**Object check failed.** At the existing 0.30 knife score threshold the model returned zero candidates for 19 labelled images containing one knife each. Recall on this small set was 0/19. Precision is undefined. No knife candidate appeared in the CAVIAR excerpts. These recordings do not provide exhaustive object labels. The existing kitchen-still demo cannot establish effectiveness on handheld objects. There is no firearm or person-to-object association test.

## Changes and remaining limits

- Upload now accepts .mpg and .mpeg. The browser receives an H.264 preview. The worker analyzes the retained original to avoid new compression losses. Both copies are deleted together by source deletion and retention. This costs extra storage. Existing compressed uploads cannot recover lost detail.
- The complete 390-frame shop source decoded into a 390-frame browser preview with identical timestamps in the conversion check. Missing timestamps now continue from the previous presentation time.
- ByteTrack previously received only boxes above the new-track threshold. It now also receives scores from 0.10 for matching existing tracks. Weak boxes alone cannot start tracks. Existing thresholds for new tracks, standalone person metrics and knife review remain unchanged. A recovered association can still be wrong.
- Compared RGB and BGR input on these development clips. The RGB run missed the fence exit. Retained the existing BGR input convention for this ONNX path. No general ranking follows from this comparison.
- Monitoring warns that empty output does not establish absence. Use the original source for manual review.

## Reproduction

From the project root with the environment active and the verified checkpoint installed, run the following. Only the first command fetches public inputs. It reuses local files. Some large source videos are intentionally represented by byte ranges. Use the exported excerpts for playback. The scripts use temporary databases and do not add events to your working history.

```powershell
python -m scripts.cctv_sources
python -m scripts.cctv --export
python -m scripts.cctv
python -m scripts.knife_frames
python -m pytest -q
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend test
```

The local files in datasets/cctv/excerpts include normalized region coordinates in the JSON files. Upload Browse2Stop-source.mpg for the original stationary test. Use Browse2Stop.json for its geometry. The other MP4 files are trimmed and re-encoded without audio. Reports are saved in reports/cctv.json and reports/knife_frames.json. Each API test checks completion, pending review state, JPEG retrieval and output availability. Review the recorded event lists for discrepancies.

The tests use development scenarios without a held-out split. New testing requires independent authorized footage. For the object module the outstanding input is a licensed, continuous, annotated staged CCTV recording with ordinary-object controls.

## Additional CAVIAR recordings

The EC Funded CAVIAR project/IST 2001 37540 supplied six more video views and XML tracks under the [CAVIAR terms](https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/). The two shop angles show the same scene. The input files under datasets/cctv/extra are 1,600,000-byte MPEG prefixes. Use the complete *-test.mp4 excerpts for replay. Each has a JSON file containing the source and normalized zones. These silent H.264 derivatives use the published 25 fps frame grid because some source timestamps repeat or jump. Compression can affect detections.

From the repository root with the environment active and verified YOLOX weights installed, run the following commands.

~~~sh
python -m scripts.more_cctv Meet_WalkTogether2 Walk2 Meet_WalkSplit TwoEnterShop1front TwoEnterShop1cor Meet_Crowd
python -m scripts.more_cctv --summary
~~~

The script uses temporary application storage and checks upload, region creation, processing, frame count, pending status, JPEG response headers and output retrieval. Each clip has a small upper-left control zone. Both the annotations and the application produced zero control events. The knife option was enabled. No knife candidates appeared and there are no verified positive knife labels in this test.

| Recording | Frames | Reference events | Matched | Missed | Unmatched output |
|---|---:|---:|---:|---:|---:|
| Meet_WalkTogether2 | 95 | 3 | 2 | 1 | 1 |
| Walk2 | 125 | 5 | 2 | 3 | 0 |
| Meet_WalkSplit | 125 | 4 | 1 | 3 | 8 |
| TwoEnterShop1front | 125 | 4 | 0 | 4 | 0 |
| TwoEnterShop1cor | 150 | 6 | 6 | 0 | 0 |
| Meet_Crowd | 120 | 5 | 0 | 5 | 1 |
| **Total** | **740** | **27** | **11** | **16** | **10** |

The existing event evaluator matches by recording, region and event type within 0.5 s, one to one without comparing identities or direction. Reference events come from applying the application rules to annotated box bases. The 29.6 seconds of selected clips produced 52.4% precision, 40.7% recall and 45.8% F1 against this derived reference. Mean absolute timing error across the 11 matches was 0.087 s. These are development comparisons with incomplete scene labels. They cannot establish deployment accuracy or false alarms per hour.

Four of six crossings, four of ten prolonged visits and two of four stationary intervals matched. One simulated fence entry matched. Neither fence exit matched. In Meet_WalkTogether2 the exit was 0.84 s early and counts as both missed and unmatched. Meet_WalkSplit produced a repeat visit with no corresponding reference event. Distant subjects and crowded views warrant further review. The test does not isolate a single cause.

Raw comparisons and summary are in reports/extra. Recordings and generated reports remain local.

### OpenCV playback and event check

Run `python -m scripts.more_cctv vtest` to download the first 1.5 MB of [OpenCV vtest.avi](https://github.com/opencv/opencv/blob/4.x/samples/data/vtest.avi) and process an 80-frame H.264 excerpt. The API recorded simulated strip exit at 1.7 s, line crossing at 2.6 s and strip entry at 6.4 s. No corresponding annotations were used. These three observations are excluded from scoring.

## Physical fences and additional lobby checks

The [Fence_Security repository](https://github.com/jongkim228/Fence_Security) lists three MOV files as demo test samples. The downloads matched the source Git blob IDs below. Keep them local. Redistribution rights were not established. These are moving-camera examples with playback overlays and no independent event annotations. They provide qualitative evidence only.

| File | Git blob ID | Visual review | SENTINEL on 15 Hz replay |
|---|---|---|---|
| Test_sample.mov | 129aced02224a7627aee69e272bd7e88c674b647 | One visible passage over chain link | Entry at 2.13 s on track 0 and exit at 6.33 s on track 2 |
| Test_sample1.mov | a80d394d7437c8de2e9ffed34a3a45f9548d4e22 | Two people go over a fence in succession | Three exits and two entries on three IDs. The first person starts at the fence |
| Test_sample2.mov | 92353a45ab471c2a8cb0670f3a3d0e3bcece28f5 | One passage over a railing | Three entries and two exits on track 0. After the passage the box base moves around the region edge |

Use the three MOV files in datasets/fence and run these commands in the activated environment.

~~~sh
python -m scripts.fence_check
python -c "from scripts.fence_check import run; run(2,1)"
python -m scripts.lobby_check
~~~

The first run re-encodes every fourth decoded frame with its original time and resolution. It processed 146, 183 and 100 frames respectively. Fixed image polygons were chosen from previews before inference. No alerts occurred in the top-right control region. A region transition reports only a tracked bounding box base changing sides. An initial observation inside a region does not imply entry. Camera motion can move the real fence relative to the polygon. Do not count entries as physical passages or assume different IDs belong together.

The lobby check uses local ref-Browse1.mpg, ref-Walk1.mpg and ref-Browse2.mpg prefixes plus check-br1gt.xml, ref-wk1gt.xml and ref-br2gt.xml in datasets/cctv. These are additional excerpts from the EC Funded CAVIAR project/IST 2001 37540 under the [same CC BY-SA terms](https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/). The source frame intervals are 0–124, 245–369 and 375–504 respectively, converted to H.264 at 25 Hz. These excerpts do not overlap prior scored intervals. The source recordings are not all independent.

| Excerpt | Matched / reference | Other observations |
|---|---:|---|
| Browse1 | 1 / 4 | One missed crossing, one missed entry and one missed prolonged visit |
| Walk1 | 1 / 4 | One extra crossing, two missed prolonged visits and a missed stationary event |
| Browse2 | 3 / 3 | Line crossing and simulated strip entry and exit all within 0.04 s |

The same one-to-one evaluator with 0.5 s tolerance gave 5 matches, 6 misses and 1 unmatched prediction. All three prolonged visits were missed. The small sample and derived labels limit interpretation. Fence videos are excluded from these counts. Raw reports and geometry are in reports/fence. Replay MP4 files are in datasets/fence and datasets/cctv/extra.
The original Test_sample2.mov upload processed 397 frames. Six region transitions occurred at 0.07, 1.23, 2.90, 3.27, 3.53 and 4.03 seconds. Repeated transitions persisted with the original input. This comparison changes both frame sampling and encoding.
