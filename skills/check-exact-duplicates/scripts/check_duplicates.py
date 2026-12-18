"""Find byte-identical copies among explicitly selected local MOV, MP4 and M4V files."""

from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

BLOCK = 1024 * 1024
MAX_FILES = 64
MAX_TOTAL = 64 * 1024**3


def _video_stream(stream, size):
    """Look for a standard ISO BMFF video handler. Do not follow media references."""
    budget = 8192

    def boxes(start, end):
        nonlocal budget
        while start + 8 <= end:
            budget -= 1
            if budget < 0:
                raise ValueError("Too many container boxes to inspect.")
            stream.seek(start)
            header = stream.read(8)
            length = int.from_bytes(header[:4], "big")
            if length == 1:
                length = int.from_bytes(stream.read(8), "big")
            elif length == 0:
                length = end - start
            payload = stream.tell()
            if payload > start + length or start + length > end or payload <= start:
                raise ValueError("Malformed media container.")
            yield header[4:], payload, start + length
            start += length

    def matches(start, end, chain):
        for kind, body, stop in boxes(start, end):
            if kind != chain[0]:
                continue
            if len(chain) > 1:
                if matches(body, stop, chain[1:]):
                    return True
            elif stop >= body + 12:
                stream.seek(body + 8)
                if stream.read(4) == b"vide":
                    return True
        return False

    return matches(0, size, (b"moov", b"trak", b"mdia", b"hdlr"))


def _signature(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _open_file(raw, stack):
    if not isinstance(raw, (str, Path)):
        raise ValueError("Provide explicit video filenames.")
    name = str(raw)
    if (
        "://" in name
        or name.lower().startswith("file:")
        or name.startswith(("//", "\\\\"))
        or "\0" in name
        or Path(name).suffix.lower() not in {".mp4", ".mov", ".m4v"}
    ):
        raise ValueError("Choose local MOV, MP4 or M4V files.")
    before = os.lstat(name)
    if not stat.S_ISREG(before.st_mode) or before.st_size == 0 or not before.st_ino:
        raise ValueError(
            "Use nonempty regular files with stable identities. No symlinks."
        )
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(name, flags | getattr(os, "O_BINARY", 0))
    stream = stack.enter_context(os.fdopen(fd, "rb"))
    if _signature(os.fstat(fd)) != _signature(before):
        raise ValueError("An input changed during selection.")
    return stream, _signature(before)


def _digest(stream, size):
    remaining = size
    stream.seek(0)
    digest = sha256()
    while remaining:
        chunk = stream.read(min(BLOCK, remaining))
        if not chunk:
            raise ValueError("A video changed during hashing.")
        digest.update(chunk)
        remaining -= len(chunk)
    return digest.digest()


def _same_bytes(left, right, size):
    left.seek(0)
    right.seek(0)
    while size:
        take = min(BLOCK, size)
        chunk = left.read(take)
        if len(chunk) != take or chunk != right.read(take):
            return False
        size -= take
    return True


def check(paths: list[str]) -> dict:
    """Use one-based input positions. Keep aliases separate from independent copies."""
    if not isinstance(paths, list) or not 2 <= len(paths) <= MAX_FILES:
        raise ValueError("Select 2 to 64 video paths.")
    files = {}
    aliases = defaultdict(list)
    by_size = defaultdict(list)
    copies = []
    total = 0
    try:
        with ExitStack() as stack:
            for index, name in enumerate(paths, 1):
                stream, signature = _open_file(name, stack)
                files[index] = (stream, signature)
                group = aliases[signature[:2]]
                group.append(index)
                if len(group) > 1:
                    continue
                size = signature[2]
                total += size
                if total > MAX_TOTAL:
                    raise ValueError("Select at most 64 GiB of distinct files per run.")
                if not _video_stream(stream, size):
                    raise ValueError(f"Input {index} has no supported video track.")
                by_size[size].append(index)

            for size, indices in by_size.items():
                if len(indices) < 2:
                    continue
                by_digest = defaultdict(list)
                for index in indices:
                    stream = files[index][0]
                    buckets = by_digest[_digest(stream, size)]
                    for bucket in buckets:
                        if _same_bytes(stream, files[bucket[0]][0], size):
                            bucket.append(index)
                            break
                    else:
                        buckets.append([index])
                for buckets in by_digest.values():
                    for bucket in buckets:
                        if len(bucket) > 1:
                            copies.append(
                                {"input_indices": bucket, "bytes_per_file": size}
                            )

            for index, (stream, signature) in files.items():
                if (
                    _signature(os.fstat(stream.fileno())) != signature
                    or _signature(os.lstat(paths[index - 1])) != signature
                ):
                    raise ValueError("An input changed during comparison. Run again.")
    except OSError as exc:
        raise ValueError("Cannot read a selected local video.") from exc
    return {
        "selected_count": len(paths),
        "distinct_file_count": len(aliases),
        "same_file_references": [group for group in aliases.values() if len(group) > 1],
        "exact_duplicates": sorted(copies, key=lambda group: group["input_indices"][0]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+")
    try:
        print(json.dumps(check(parser.parse_args().paths), indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
