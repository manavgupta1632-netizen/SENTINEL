# SENTINEL KNOWN_LIMITATIONS

See the [V1.1 reliability report](RELIABILITY.md) for the current measurements, scope and outstanding checks. Earlier checkpoints below describe the version tested at the time.

- Local single-user prototype with one worker and no authentication. Keep it on loopback. Use trusted authorized media only. Application-level size checks run after multipart parsing. Browser compatibility varies for MOV and AVI. Prefer H.264 MP4. No audio in derived files.
- Camera records up to 60 seconds before upload, sampled around 10 Hz. Browser memory, camera permissions and device timing affect capture. Tested with Chrome simulated input only. Playback controls sit below the drawing surface.
- YOLOX requires compatible raw 640 COCO output. Health checks file presence. Inference verifies tensor shape. Missing or malformed assets can fail a run. CPU throughput may be below source speed. The first unassociated boxes may have no tracked overlay. IDs may fragment or switch with occlusion. Trail length is 48 samples. Lost-track buffer is 15 frames at nominal 30 Hz.
- Bottom centers approximate ground contact. Region edges use 0.004 normalized deadband. No event is inferred from an initial position. Same track, zone and event type within 0.6 s are suppressed. Gaps above 1 s reset the spatial state. Missing PTS falls back to frame index divided by average FPS, default 25. Timing on malformed or variable-rate inputs without PTS can be inaccurate.
- Fence events indicate occupancy changes in drawn regions only. Explanations describe measurements. There is no inference of ownership, intent or identity.
- Source files and SQLite records are local and unencrypted. Pixelation is a visual aid and cannot guarantee anonymity. Sampled clips contain recent frames at nominal 5 Hz. Output video excludes region graphics that are drawn in the browser. Deletion is logical, without secure erasure of storage blocks or backups. Aggregate reports can outlive source deletion. A crash during file operations can leave orphan media.
- Real benchmark data and specialist weights are unavailable. No accuracy or operational readiness claim. Linux setup is documented but untested here.

## Future improvements

Validate on independently annotated scenes, test additional camera hardware, improve long-recording memory usage and event pagination, add retention reconciliation for orphan files, and test codecs and screen readers across supported desktops.


## Version 1.0 scope

- A repeat visit requires two observed entries to the same restricted zone between 1 and 30 video seconds apart with an intervening exit. Repeated turns require two qualifying reversals within 15 s in one visit. The reversal cooldown is 3 s. A stationary event uses a 0.02 normalized radius for 3 s. These are demonstration thresholds. A track lost for over 1 s resets the visit. Normal walking and waiting can satisfy these rules.
- The knife channel uses a 0.30 score threshold with the verified checkpoint. This low exploratory threshold can produce false positives. The two-second gap rule groups detections across the entire frame, so simultaneous objects share one review. The three-second kitchen demonstration repeats one photograph. A second kitchen example was missed. No inference of weapon possession or intent is supported.
- The [CCTV checks](CCTV_TESTS.md) found that the knife feature missed 19 of 19 labelled examples. Re-encoding a low-resolution scene also lost a stationary track. Review original footage.
