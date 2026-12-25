# Operator guide

## Monitoring a run

Start a recording and watch the progress bar. The percentage uses processed video time divided by estimated recording duration. It stays below 100% while processing. Files without a reliable duration show elapsed video time instead. Remaining time is an estimate after at least ten frames. Pause hides the estimate. Resume continues the same session. Stop keeps the available partial output. Controls are disabled while stopping.

Mean CPU is cumulative CPU time of the local server process divided by elapsed time and logical processor count. Peak RAM is sampled process memory in MiB. These figures include other work inside the server, exclude the browser and are not total system usage. Processing FPS and mean frame time measure frame work. Active time excludes pauses. A dash means the value is unavailable.

In Settings, the experimental zone filter can delay side changes caused by bounding-box width changes. It can also miss real transitions. It defaults to off. Save settings before starting another session.

In Model Evaluation, open Recording comparison and use Download comparison CSV. Each recording has standard and crop rows. The label-derived visit scores describe saved experiments. Changing settings does not rerun them. If data is absent, follow [the reproduction steps](DIAGNOSTICS13.md#reproduce).

## Small-person experiments

Selective crop and combined modes learn typical box heights in eight horizontal image bands for the current recording. They use recent strong detections from the focus rectangle. This assumes a fixed camera. Multiple ground levels, camera movement or changing zoom may give misleading size estimates. No physical distance is estimated. A weak crop detection can also help recover a recently missing track when only one match is plausible. A predicted location alone cannot generate an alert.

For recorded videos, the zone dwell clock can include the observation just before a new ID was confirmed if both positions are clearly inside the zone, overlap is unambiguous and the observations are at most 100 ms apart. Evidence still comes from the frame where the threshold was reached.

With cropping enabled, a strong crop can support a weaker current-frame observation for less than 0.2 seconds. An empty frame never supplies a new box. The score shown is the current observation's original confidence. If a person stays just inside a polygon edge, at least three distinct observations spanning 0.1 seconds with gaps no longer than 0.1 seconds can establish presence. Positions on the edge do not qualify for this rule. Virtual lines and fence regions are unchanged.

Open Settings and select **Small-person detection**. Leave it off for routine monitoring. For a low-load test, choose one CPU inference thread and Adaptive confidence. Set the rectangle edges as percentages of frame width and height from the upper left, then save and start a new analysis. This setting applies across videos. Check the rectangle when switching cameras. It is independent of the polygons used for events.

Adaptive mode allows a weaker small box to start a track after five consecutive observations in the rectangle. The original score remains visible. Selective crop runs the same model over that rectangle up to five times per video second and merges eligible small boxes into the full-frame detections. The combined option does both. Crops can increase processing time and extra alerts. The synthetic demo bypasses these modes. See [measured tradeoffs](V1.3_REPORT.md#small-and-distant-people).

**Amber boxes marked ?** show unassigned observations. These may appear in previews and derived video. They have no track ID, do not accumulate dwell time and cannot generate alerts. A proposal can fill a brief gap for one recent track if the match is unambiguous. Crop-only observations cannot start new tracks. See [current tracking results](V1.3_REPORT.md#tracking-and-detection-fusion).

Use a trusted local machine with explicitly authorized test scenes. Open http://127.0.0.1:8000 in Chrome. No login or network sharing is provided.

For a guided demonstration pick any preset on Monitoring, then press Start. Each preset creates a new local source. All four create editable regions. Delete unwanted sources with the trash button.

1. In Monitoring select Upload video for a local file, Synthetic demo for the grid walk or Camera for a consented test. Camera requests video only. Finish recording to save an MP4 source (up to 60 seconds at approximately 10 Hz). Analysis starts separately.
2. Select Zone Editor. Pause the preview on a suitable frame. Leave the name blank for an automatic name or enter a unique one. Click three or more vertices in order, or drag across the frame to make a rectangle. Select Virtual line and click two endpoints or drag once. Adjust handles, undo or clear as needed. Click Save region and check the message below the button. A validation error preserves the draft. Use the playback controls below the drawing surface. Use Edit to change an existing shape. Saved changes apply on the next run.
3. Return to Monitoring. Start runs one job at a time. Pause suspends processing after the current frame. Resume continues it. Stop finalizes available frames. The camera should remain fixed. Keep the local server running while processing.
4. Inspect the preview and incident feed. A number is temporary within that run. Switch between output and source after completion. Browser playback controls and analysis pause are independent.
5. Open Event History, filter by recording or review status, and inspect the timestamp, explanation, image and optional clip. Select each timeline row to see its own evidence. Your decision covers all observations in this incident. New evidence returns it to pending review. Confirm only the observed geometry or timing. Dismiss false positives or choose uncertain. Pending reopens review. No decision triggers another action.
6. Analytics separates demo sources and uploaded runs. Type counts measure events. Review counts measure incidents. Model Evaluation lists runtime data and imported evaluation reports. A review decision is not test ground truth.
7. Settings apply to subsequent runs. Pixelation affects derived images, clips and output only. Check frames manually before sharing. Delete a recording with the trash icon to remove its runs and reviews. Automatic purge runs at startup based on upload age, including synthetic sources.



## V1.3 prolonged visits

The local worker uses the same dwell duration you set in the zone editor. A presence observation requires the same temporary track inside the region on at least 80% of distinct video timestamps during the visit. Frames without a detection count toward the denominator. A short occlusion can delay an observation. More than one second without reliable position resets the visit. The explanation includes the observed count and total timestamps. Repeated timestamps do not add evidence. This describes visible presence only.

When a zone extends to the lower image edge, a clipped box can still count as present along that segment. Review the snapshot because the actual feet may be out of view. Internal boundaries and corners still reject ambiguous positions. The tracker keeps a lost ID available for up to 0.7 seconds by default. Missing frames supply no additional visual evidence. In a crowd a different person can still take over a track.

In the MOT17 table arrows show the original and revised ID switch and extra alert counts when comparison reports exist. These are archived development measurements, independent of your own current recording or selected model.

Open Model Evaluation and look for **Prolonged visits · MOT17**. The table appears when the local reports exist. The two rows cover identical recordings. The 30 Hz run uses every frame. The 5 Hz run samples every sixth frame. Neither changes the settings used when you upload your own recording.

The first two columns after the sampling rate show matched visits divided by reference visits. “Already inside” means the visit started in the first frame. “Later visits” includes entries, returns and people first annotated inside the region after playback began. Time alone can match a different person in a crowd. Precision, recall and F1 use the stricter time and overlap check. See [evaluation methods](EVALUATION.md).

## V1.2 workflow

While a run is active, progress uses the source duration if the header appears consistent. Timing can be approximate. Missing or conflicting rates can suppress estimates. A paused run freezes its elapsed progress. After interruption press Start to begin a separate run with the current regions and settings. Previous evidence remains in Event History until deletion or retention expiry. Settings shows disk usage.

In Model Evaluation select Recordings. The comparison is a development benchmark independent of the selected recording. Filter Case review by clip or outcome. Select a clip name to seek to the reference time, or to the observed time for extras. The source player has no overlays. A missing or changed local clip cannot be previewed. CSV always includes every case. Print / Save PDF uses the selected rows and omits video. Imported test manifests are shown separately.

## Region recovery and keyboard entry

If saved regions fail to load, select **Retry regions** on the same recording. Save and Start remain unavailable until loading succeeds. Switching recordings resets the draft.

In Zone Editor, open **Enter coordinates by keyboard**. Enter horizontal and vertical percentages from the top left, then press Enter or choose **Add point**. Repeat for two endpoints or at least three polygon vertices. Use Undo to correct a point, then choose **Save region**.
