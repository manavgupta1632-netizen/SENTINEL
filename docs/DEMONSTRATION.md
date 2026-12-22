# Version 1.0 demonstration script

On Monitoring select a scenario and press Start. Let processing finish. Inspect the event feed and open a card to review the snapshot. Use Event History to revisit a decision. No special configuration is needed with default settings.

| Scenario | Input | Expected observations |
|---|---|---|
| Restricted movement | Synthetic back-and-forth track | Entry, repeated turns, exit, another entry and repeat visit |
| Border crossing | Synthetic track through a finite line | One crossing with image direction |
| Loitering | Synthetic stop inside No entry | Entry, presence after 2 s, stationary after 3 s of little movement, exit |
| Fence region | Synthetic walk through a narrow strip | Fence entry and fence exit |
| Knife candidate | Licensed Santoku still with real inference | One pending object candidate. Inspect and dismiss the ordinary kitchen context. |

Movement observations must be enabled in Settings for turns, visits and stationary events. A virtual crossing says nothing about permission. A fence strip does not establish contact with a physical fence. The object example does not include a person or demonstrate possession.

## Custom synthetic exercise

1. Start the server. Open Monitoring and select Synthetic demo. Explain that a generated rectangle replaces detections in this source.
2. Open Zone Editor and draw East with corners near (25%,20%), (75%,20%), (75%,85%), (25%,85%). Set dwell to 2 s and save. Add a vertical line at 50% width between 20% and 85% height. Save as Midpoint.
3. Start analysis. Pause and resume. Point out the temporary ID, trail, entry, prolonged presence, crossing and exit. Their order depends on geometry. Compare playback time with the event timestamp.
4. Inspect an event snapshot, set uncertain and then dismiss. Show the changed counts under Analytics → Synthetic demo. Explain why the exercise cannot estimate detection accuracy.
5. Show the CPU measurements, model hash and unavailable experimental module. Delete the source to clear its evidence.

## Presentation outline

- Motivation and authorized research boundaries
- Source, detector, tracking and review architecture
- Normalized geometry and presentation time
- Live synthetic exercise and evidence review
- Test methodology, held-out splits and CPU observations
- Failure modes, privacy, human judgment and future studies
