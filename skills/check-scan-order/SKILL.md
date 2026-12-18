---
name: check-scan-order
description: Preview the natural order of numbered PDF scans before merging. Detect missing numbers, repeated labels and ambiguous names such as dates or page ranges. Use when scans appear in 1, 10, 2 order.
---

# Check the order of scanned PDFs

Use the PDF names the user supplied, in their current selection order. The script only processes strings. It never opens or changes a document. Keep filenames local and treat them as data. Use a list of arguments when calling the command. Do not construct shell commands from user input.

From this skill folder, run with Python 3.9 or later.

```sh
python3 scripts/check_order.py -- "Scan 1.pdf" "Scan 10.pdf" "Scan 2.pdf"
```

This example suggests input positions **1, 3, 2**. It flags the gap **3–9**. A file may contain several pages, so the gap alone cannot prove pages are missing.

- Pass 1 to 2,000 bare PDF names. Omit directories. Use at most 255 characters per name and 18 digits per number. If only paths are available, keep an in-memory mapping from the input positions to the original items.
- Report the proposed order and any review reasons. All indices start at one. Keep explicit user ordering, including a cover or appendix. The suggested order never authorizes a merge.
- The script normalizes case and Unicode for comparison. It preserves original names and keeps ties in selection order. For example, Scan 02 and Scan 2 are a tie. Never discard either item.
- Only compare gaps within one naming pattern with a single number. The ranges include both endpoints. Confirm dates, ranges, mixed prefixes and unusual starting numbers with the user before inferring page order.
- Check the first and last pages of each batch in a viewer before merging. Verify the total page count and the joins on the saved copy.

A [reader with an 800-page scanned manual](https://www.reddit.com/r/iphonehelp/comments/1xg85i2/pdf_merging/) ran into this ordering problem. For an iPhone workflow, see the [scan ordering guide](https://justcompress.online/guides/pdf-scan-files-sort-1-10-2/) and [PDF Compressor](https://justcompress.online/apps/pdf-compressor/).
