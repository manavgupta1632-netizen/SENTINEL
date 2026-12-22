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
