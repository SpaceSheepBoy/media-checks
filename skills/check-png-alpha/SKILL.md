---
name: check-png-alpha
description: Measure whether a local PNG has transparent or partially transparent pixels. Use when a cutout looks white in a preview, a logo loses transparency after sharing, or someone wants to verify actual PNG alpha values.
---

# Check PNG transparency

Use Python 3 with Pillow already installed locally. This offline script reads a static PNG and writes only JSON. It supports 8-bit samples and indexed PNGs up to 32 MiB, 25 million pixels and 20,000 pixels per side. It rejects APNG and 16-bit samples.

Run from this skill folder. For a sharing problem, inspect the original export and the downloaded copy separately.

```sh
python3 scripts/check_png.py "/path/to/original.png"
python3 scripts/check_png.py "/path/to/received.png"
```

- Report the counts and percentages for transparent (alpha 0), partially transparent (1–254) and opaque (255) pixels. An alpha channel can be fully opaque. Indexed PNGs can use a transparency table.
- If only the original uses transparency, check whether sharing flattened the image. Send the original as a file attachment and check the new download. A JPEG cannot retain transparency. Changing its extension cannot restore it.
- A white preview alone is inconclusive. Place the PNG over a dark layer to check the edges and gaps. Counts alone cannot identify which pixels belong to the background.
- Exit code 2 means the file could not be checked. Never count an unsupported file as opaque.

See the [PNG specification](https://www.w3.org/TR/png-3/) for alpha values. For an iPhone cutout export with a transparent background, see [White Background Photo Cutout by Space Sheep Studio](https://justcompress.online/apps/cutout/).
