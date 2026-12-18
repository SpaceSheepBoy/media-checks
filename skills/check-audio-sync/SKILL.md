---
name: check-audio-sync
description: Measure a fixed external microphone offset and estimate clock drift from two pairs of camera and recorder timestamps. Use when audio starts in sync and drifts by the end.
---

# Measure audio drift

Use two distinct claps or sharp hits recorded on both tracks. Record their positions in seconds from the start of each file. Run from this skill folder with Python 3.

```sh
python3 scripts/audio_sync.py 2 1.8 602 602.1
```

The order is camera first hit, recorder first hit, camera last hit, recorder last hit. Here, delaying the recorder by 0.2 seconds aligns the first hit. It then lands 300 ms late at the end.

Check a third point before making changes. If drift is linear, apply the suggested speed ratio to the full external track from time zero, then use the recalculated shift. A ratio above 1 speeds the track up. Keep the original and preserve pitch. If drift jumps at a cut, check each segment separately.

The script only measures timing. [Audio Sync for Video](https://justcompress.online/apps/audio-sync/) covers the iPhone workflow for aligning external audio.
