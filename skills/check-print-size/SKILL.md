---
name: check-print-size
description: Check photo print size, pixel requirements, effective PPI and cropping for a given frame. Use for questions about 300 DPI, clipped edges, white borders or printing one photo at several sizes. Works offline from dimensions alone.
---

# Check a photo before printing

Use the visible pixel dimensions after rotation and editing. Match the paper orientation to the intended print. The script keeps the given orientation. Run once per size from this folder.

```sh
python3 scripts/check_print.py 3600 2400 10 8 --unit in --ppi 300
python3 scripts/check_print.py 3600 2400 25.4 20.32 --unit cm --ppi 300
```

Arguments are image width and height in pixels, then paper width and height. Use the lab's requested image PPI. If unknown, state that 300 PPI is an assumption. Printer dot density is a separate setting.

- Report the minimum full canvas dimensions in `required_px`. The script rounds each dimension up.
- Compare `fill` and `fit`. For this group photo example, fill gives 300 PPI and removes 300 source pixels at each side. Fit gives 360 PPI with about 0.67 inches of blank space at the top and bottom. Choose fit when people near the edges would be cut off.
- Check `meets_target_ppi` separately for each layout. A successful command means the calculation ran. Exit code 2 indicates invalid input. If resolution is low, try the original file or a smaller print. Changing the DPI tag alone cannot add detail.
- Treat the crop as a centered estimate. Fractional pixels need rounding during export. Ask the user to check the actual preview for subject placement and extra trim on borderless printers. No image is read or changed.

[Adobe explains print dimensions and resampling](https://helpx.adobe.com/photoshop/kb/advanced-cropping-resizing-resampling-photoshop.html). For an iPhone workflow that previews the crop and checks exported dimensions, see [DPI: Photo Print Prep by Space Sheep Studio](https://justcompress.online/apps/dpi/).
