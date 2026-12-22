# Operator guide

Use a trusted local machine with explicitly authorized test scenes. Open http://127.0.0.1:8000 in Chrome. No login or network sharing is provided.

For a guided demonstration pick any preset on Monitoring, then press Start. Each preset creates a new local source. The first four also create editable regions. Delete unwanted sources with the trash button.

1. In Monitoring select Upload video for a local file, Synthetic demo for the grid walk or Camera for a consented test. Camera requests video only. Finish recording to save an MP4 source (up to 60 seconds at approximately 10 Hz). Analysis starts separately.
2. Select Zone Editor. Pause the preview on a suitable frame. Leave the name blank for an automatic name or enter a unique one. Click three or more vertices in order, or drag across the frame to make a rectangle. Select Virtual line and click two endpoints or drag once. Adjust handles, undo or clear as needed. Click Save region and check the message below the button. A validation error preserves the draft. Use the playback controls below the drawing surface. Use Edit to change an existing shape. Saved changes apply on the next run.
3. Return to Monitoring. For authorized staged footage only, optionally check Experimental knife review before starting. The setting clears when switching recordings. A candidate belongs to the frame and requires human review. A kitchen knife can be an ordinary household object. Start runs one job at a time. Pause suspends processing after the current frame. Resume continues it. Stop finalizes available frames. The camera should remain fixed. Keep the local server running while processing.
4. Inspect the preview and event feed. A number is temporary within that run. Switch between output and source after completion. Browser playback controls and analysis pause are independent.
5. Open Event History, filter by recording or review status, and inspect the timestamp, explanation, image and optional clip. Confirm only the observed geometry or timing. Dismiss false positives or choose uncertain. Pending reopens review. No decision triggers another action.
6. Analytics separates demo sources (including the licensed still) and uploaded runs. Model Evaluation lists runtime data and imported evaluation reports. A review decision is not test ground truth.
7. Settings apply to subsequent runs. Pixelation affects derived images, clips and output only. Check frames manually before sharing. Delete a recording with the trash icon to remove its runs and reviews. Automatic purge runs at startup based on upload age, including synthetic sources.


