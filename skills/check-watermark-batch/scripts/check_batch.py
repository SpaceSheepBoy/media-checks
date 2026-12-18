"""Audit explicitly supplied, anonymously numbered PDF exports. No recipient data."""

from collections import Counter
import json
import logging
import os
import re
import stat
import sys
import warnings


def read_pages(filename, reader):
    """Only open a regular file in this working folder. Reject links and special files."""
    if not hasattr(os, "O_NOFOLLOW"):
        return None

    def opener(path, flags):
        return os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK)

    try:
        if not stat.S_ISREG(os.lstat(filename).st_mode):
            return None
        with open(filename, "rb", opener=opener) as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None
            pdf = reader(stream, strict=True)
            return None if pdf.is_encrypted else len(pdf.pages)
    except Exception:
        # A parser exception can contain private document fragments.
        return None


def audit(copies, pages, rows):
    expected = {f"{i:03d}" for i in range(1, copies + 1)}
    occurrences = Counter(label for label, _ in rows)
    missing = sorted(expected - occurrences.keys())
    extra = sorted(occurrences.keys() - expected)
    repeated = sorted(label for label, count in occurrences.items() if count > 1)
    wrong = []
    unreadable = []
    for position, (label, count) in enumerate(rows, 1):
        if count is None:
            unreadable.append({"id": label, "input": position})
        elif count != pages:
            wrong.append({"id": label, "input": position, "pages": count})
    return {
        "scope": "Anonymous IDs and page counts only. Watermarks are unverified.",
        "counts_match": not (missing or extra or repeated or wrong or unreadable),
        "expected_copies": copies,
        "expected_pages_per_copy": pages,
        "expected_total_pages": copies * pages,
        "submitted_entries": len(rows),
        "submitted_total_pages": None if unreadable else sum(n for _, n in rows),
        "missing_ids": missing,
        "duplicate_ids": repeated,
        "unexpected_ids": extra,
        "wrong_page_counts": wrong,
        "unreadable": unreadable,
    }


def check(args):
    # Reject the entire input before opening any file. Never echo an invalid argument.
    if not (6 <= len(args) <= 2005 and args[0] == "--copies" and args[2] == "--pages"):
        raise ValueError
    if not re.fullmatch(r"[1-9][0-9]{0,2}", args[1]) or not re.fullmatch(
        r"[1-9][0-9]{0,4}", args[3]
    ):
        raise ValueError
    copies, pages = int(args[1]), int(args[3])
    mode, items = args[4], args[5:]
    if mode == "--counts":
        if not all(re.fullmatch(r"[0-9]{3}=(?:0|[1-9][0-9]{0,4})", x) for x in items):
            raise ValueError
        rows = [(x[:3], int(x[4:])) for x in items]
    elif mode == "--files":
        if not all(re.fullmatch(r"copy-[0-9]{3}\.pdf", x) for x in items):
            raise ValueError
        previous = logging.root.manager.disable
        try:
            logging.disable(logging.CRITICAL)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                from pypdf import PdfReader

                rows = [(x[5:8], read_pages(x, PdfReader)) for x in items]
        finally:
            logging.disable(previous)
    else:
        raise ValueError
    return audit(copies, pages, rows)


def main(args):
    try:
        report = check(args)
    except ImportError:
        print(
            json.dumps(
                {"error": "File mode needs pypdf. Use --counts for a manual audit."}
            )
        )
        return 2
    except Exception:
        print(
            json.dumps(
                {
                    "error": "Invalid input. Use anonymous three-digit IDs only. See SKILL.md."
                }
            )
        )
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["counts_match"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
