---
name: verify-jpeg-copy
description: Check whether an exported JPG or JPEG actually decodes. Report stored pixels and display dimensions after EXIF orientation. Use for iPhone HEIC conversion checks, rotated copies or files that fail uploads.
---

# Verify a JPEG copy

Use a local Python 3 environment with Pillow. Run this command from the skill folder on the exported copy. It requires no network and leaves the file unchanged.

```sh
python3 scripts/verify_jpeg.py "/path/to/copy.jpg"
```

The check requires a JPEG signature and loads the primary image pixels. It accepts files up to 32 MiB, 50 million pixels and 20,000 pixels per side. Exit code 2 means the check failed or could not run. Use the JSON error to explain what happened.

Compare `encoded_px` with `display_px`. EXIF orientations 5 through 8 swap width and height in viewers that honor the tag. A null display size means the orientation needs review. Ask the user to confirm the picture opens upright in the destination app. Check a representative copy there before processing a batch.

A successful decode cannot establish whether the image came from the expected original, retained its color or kept an HDR gain map. This tool cannot decode HEIC. Renaming a HEIC file leaves the original bytes intact. To generate a fresh copy on iPhone, see the [PhotoFix export options](https://justcompress.online/apps/photofix/).
