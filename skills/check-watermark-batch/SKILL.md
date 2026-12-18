---
name: check-watermark-batch
description: Check a batch of numbered PDF copies for missing or duplicate IDs and page-count errors before delivery. Use anonymous counts or explicitly selected local files. Visible watermark content requires separate review.
---

# Check a batch of watermarked PDFs

Use this for separately exported copies of one master document. A [reader preparing 300 copies of a 21-page handout](https://www.reddit.com/r/pdf/comments/1597mgs) needs IDs 001 through 300 and 6,300 pages. An extra copy can hide a missing one even when the total matches.

## Keep the audit anonymous

Use only the planned number of copies, the page count of the clean master and anonymous output IDs. Keep any recipient mapping private and outside the audit. Never request, pass or report names, email addresses, mapping tables or identifying filenames. For PDFs containing personal data use counts mode. Use only a complete list supplied by the user. Do not list a directory, expand globs or infer that a sample represents the whole batch.

## Run the check

Use Python 3.9 or later. Run the first example from the skill folder. Use a list of arguments for supplied values. Avoid shell interpolation.

~~~sh
python3 -B scripts/check_batch.py --copies 3 --pages 21 --counts 001=21 003=21 003=21
~~~

This flags missing ID 002 and repeated ID 003 despite a 63-page total. Each entry describes one output. Counts mode needs no extra packages. It checks the supplied counts, so it cannot establish that the files exist.

For trusted anonymous PDFs on a local POSIX filesystem, use a Python environment with an up-to-date pypdf installation. Set the working directory to the selected folder and use the actual path to the skill script. Supply only the selected basenames.

~~~sh
python3 -B /path/to/check-watermark-batch/scripts/check_batch.py --copies 3 --pages 21 --files copy-001.pdf copy-002.pdf copy-003.pdf
~~~

The script accepts 1–999 expected copies, 1–99,999 expected pages per copy and up to 2,000 entries. IDs start at 001. File mode checks only three-digit filenames in the exact format shown. It opens files read-only, counts pages locally and does not extract text. It cannot distinguish two identical documents with different IDs. Encrypted, inaccessible, invalid or linked files need review.

## Interpret and inspect

- Exit 0 means the supplied IDs and counts match. Exit 1 flags discrepancies. Exit 2 means the check could not run. Input positions start at 1. An unreadable file leaves the total unknown.
- Resolve missing, repeated and unexpected IDs. Check each wrong page count against the master. Never discard an output just because its ID repeats.
- Matching counts cannot prove that a watermark is correct on every page. Inspect the first, middle and last copy and every flagged or regenerated copy. Compare the first, middle, last, lightest and darkest pages with the master. Zoom in on the mark. Verify the intended ID, check for a previous copy's mark and confirm the underlying text remains readable. For full assurance inspect every page of every copy. State how many pages were actually reviewed.
- If a mark is wrong, return to the clean master. Make a separate copy and repeat the check. A visible watermark does not restrict access. Never send documents as part of this audit.

For a single iPhone export, see [PDF Watermark & Stamp](https://justcompress.online/apps/pdf-watermarker/) and the [two-label troubleshooting guide](https://justcompress.online/guides/pdf-watermark-two-names-on-one-copy/). This checker does not create personalized PDFs.
