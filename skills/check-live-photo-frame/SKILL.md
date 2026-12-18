---
name: check-live-photo-frame
description: Check whether a candidate time falls inside a Live Photo companion MOV video track. Use when someone wants a different moment, such as a frame without a blink. Reads track metadata only.
---

# Check a candidate Live Photo moment

Use the exported companion MOV the user selected. If only the still photo is available, ask for the corresponding MOV. A still HEIC cannot establish the motion timeline. Avoid guessing the pair from a similar filename.

Use Python 3 and FFprobe on PATH. From this folder, provide the MOV path and elapsed seconds from the beginning of its first video track. The read-only check accepts a local file up to 512 MiB. Give a time from 0 to 86400 seconds with up to nine decimal places.

```sh
python3 scripts/check_frame.py "/path/to/companion.MOV" 1.25
```

- Check `video_track` first. The script excludes attached artwork. A missing video track or unknown duration gives a null `in_range` result. Exit code 2 means the check could not run.
- A candidate time must be at least zero and strictly less than the video track duration. The script uses stream timing and excludes the exact end. An in-range time does not guarantee a frame exists at that precise instant.
- Ask the user to scrub nearby frames and check the face at full size. The reported pixel dimensions refer to the encoded video. The tool does not verify Apple pairing, extract a frame, or compare sharpness against the still.

For an iPhone workflow, see [Live Photo to Video by Space Sheep Studio](https://justcompress.online/apps/livephoto/).
