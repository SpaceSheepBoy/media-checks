---
name: check-exact-duplicates
description: Find byte-identical copies of explicitly selected local MP4, MOV or M4V videos. Distinguish repeated paths and hard links from separate files. Use when a Photos import leaves suspected duplicates.
---

# Compare selected video files

Use only videos the user explicitly selects. Keep the comparison local. Do not expand folders or wildcards, scan a Photos library, open URLs or use a network mount or cloud placeholder. Ask for local exports if needed. The script never deletes, moves or uploads files.

Run with Python 3.9 or later from this skill folder. Pass each path as a separate argument in selection order. Never interpolate untrusted filenames into shell code.

```sh
python3 scripts/check_duplicates.py -- "Original.mov" "Copy.mov" "Export.mp4"
```

Select 2–64 regular files totaling up to 64 GiB of distinct inputs. The script rejects symlink files. It checks for a standard video track in each container without decoding frames or opening linked resources. Unusual containers may be unsupported.

1. Report results by input position, starting at one. Keep the path mapping private.
2. `same_file_references` groups repeated selections and hard links by device and inode. They refer to one file. Only the first position participates in comparison with other files.
3. `exact_duplicates` contains distinct files that match in length, SHA-256 and a final byte comparison. The script reports file size. Physical storage savings depend on the filesystem.
4. An empty list means no separate identical copies were found among these inputs. Remuxing, edits or metadata changes can give the same visible footage different bytes. If a file changed during the check, wait for the export to finish before retrying.

[An iPhone user asked about missing duplicate videos in Photos](https://www.reddit.com/r/ApplePhotos/comments/1q4wdaz/can_the_duplicate_function_in_iphoto_app_find/). See the [Photos troubleshooting guide](https://justcompress.online/guides/iphone-duplicates-missing-videos/) and [Phone Cleaner](https://justcompress.online/apps/vidkit/) for the on-device workflow.
