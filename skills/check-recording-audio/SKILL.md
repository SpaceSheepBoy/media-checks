---
name: check-recording-audio
description: Detect digital silence in two test windows of a local screen recording. Use before recording a long demo when a microphone or system audio might be missing.
---

# Check the first audio stream

Use headphones. Record a short sample with spoken words but no app sound, then an app sound with the mic muted. Have the user choose the resulting MOV or MP4. Identify one full second in each section. With Python 3 and FFmpeg available, run from this directory.

```sh
python3 scripts/check_audio.py "/path/to/sample.mov" 1 4
```

The numbers are start times in seconds for the speech and app windows. The script decodes the first audio stream. It keeps both channels for the peak calculation. Digital silence means all sampled values are zero. Noise, a click or mic bleed can also produce a nonzero result.

Listen back to both sections. A multitrack recording may have the other source on a separate stream. If the file contains no stream or decoding fails, report that separately from a silent window. See the [CamRecorder Mac workflow](https://justcompress.online/apps/camrecorder/) for setup.
