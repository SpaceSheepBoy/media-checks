---
name: plan-photo-strip
description: Plan a vertical screenshot strip from ordered pixel dimensions and a target width. Calculate each scaled height, placement and final canvas size before combining photos. Use when screenshots reverse or have different widths.
---

# Plan a vertical photo strip

Collect the intended top-to-bottom order, the width and height of each image in pixels and the target width. Use dimensions after any rotation or cropping. The calculator needs no files. Keep repeated sizes and the user's order. If the sequence is unclear, ask which screenshot belongs at the top.

Run from this skill folder with Python 3.9 or later.

```sh
python3 scripts/plan_strip.py --width 1080 1440x2560 1080x2400 720x1280
```

The example gives a **1080 × 6240** canvas. The three top edges are at **0**, **1920** and **4320** pixels. The third screenshot needs enlargement.

- `input_index` starts at one. Pixel positions start at zero at the top left. Each image fills the target width. The height rounds to the nearest pixel with halves rounded up and a minimum of one pixel.
- Use each `bottom_exclusive` as the next top edge. To check a seam, compare the last row above it and the first row below it. The calculator adds no gaps and removes no repeated content.
- Flag any `upscaled` item. A target width at or below the narrowest input avoids enlargement. Check the destination's canvas limits before rendering. The calculator only plans geometry and never creates an image.
- Accept 1–1,000 images with positive integer dimensions up to 1,000,000 pixels per axis. These are input limits for the calculator. Editors may have smaller limits.

[A Shortcuts user reported reversed screenshots](https://www.reddit.com/r/shortcuts/comments/1n4ww73/reversing_screenshots/). See the [order troubleshooting guide](https://justcompress.online/guides/stitched-screenshots-reversed-iphone/) and [Combine Photos](https://justcompress.online/apps/collage-maker/) for the on-device workflow.
