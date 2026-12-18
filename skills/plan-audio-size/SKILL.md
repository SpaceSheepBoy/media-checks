---
name: plan-audio-size
description: Estimate a bitrate for a voice memo, podcast or music file that must fit an upload limit in MB. Use for size planning before encoding a single audio stream.
---

# Plan an audio export

Check the permitted format and byte limit first. Convert minutes to seconds and MiB to decimal MB (multiply MiB by 1.048576). Run from this folder with Python 3.

```sh
python3 scripts/audio_size.py 600 10 --reserve-percent 5
```

A 10-minute file under 10 MB allows 126 kbps after a 5% reserve. The largest common candidate in the list is 112 kbps. A variable bitrate encoder or large cover image can exceed the estimate.

Report the estimate and check the exported byte count. Listen to quiet passages and speech. Do not equate opening an M4A with satisfying an MP3-only form. For a phone workflow see [Audio Compressor](https://justcompress.online/apps/audio-compressor/).
