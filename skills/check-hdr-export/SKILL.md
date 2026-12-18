---
name: check-hdr-export
description: Compare HDR and SDR color tags between two local iPhone MOV, MP4 or M4V files. Use when an export looks washed out or someone needs to check an HDR to SDR delivery. Reads metadata only.
---

# Check an HDR export

Run the bundled script from this folder with Python 3 and FFprobe on PATH. Pass the original first and the export second. Keep both files local. Use a list of arguments when paths come from user input.

```sh
python3 scripts/compare.py "/path/to/original.MOV" "/path/to/export.mp4"
```

Read the JSON for the first video stream. Exit code 2 means the check failed. A successful read alone says nothing about picture quality.

- Report the transfer, primaries, matrix and range for both files. Explain HLG (`arib-std-b67`) or PQ (`smpte2084`) when present. Call out a Dolby Vision configuration separately.
- When the user needs SDR and the export still signals HDR, check output color space and tone mapping in the editor.
- If the output signals SDR, verify a bright frame on the target display before recommending another export. [These two test clips](https://justcompress.online/hdr-video-checker/#tag-test) illustrate why tags alone cannot prove tone mapping.
- For mixed or unknown signals, explain what is missing or conflicting. HEVC and 10-bit do not determine HDR by themselves.
