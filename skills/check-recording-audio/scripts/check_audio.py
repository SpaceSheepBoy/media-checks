"""Measure audio peaks in two isolated sections of a local MOV or MP4."""

import argparse
import json
from math import isfinite
from pathlib import Path
import struct
import subprocess


def peak(path, position):
    if not isfinite(position) or position < 0:
        raise ValueError("Choose a nonnegative start time.")
    # Keep both channels. A mono downmix could hide a phase-inverted signal.
    buf = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-ss",
            str(position),
            "-f",
            "mov",
            "-i",
            str(path.resolve(strict=True)),
            "-map",
            "0:a:0",
            "-t",
            "1",
            "-ac",
            "2",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "pipe:1",
        ],
        capture_output=True,
        timeout=30,
        check=True,
    ).stdout
    if len(buf) < 64000 * 0.9:
        raise ValueError("Select a full second inside the recording.")
    value = max(abs(x) for (x,) in struct.iter_unpack("<h", buf))
    return {"peak_fraction": round(value / 32768, 6), "digital_silence": value == 0}


def check(path, mic_second, system_second):
    if not path.is_file() or path.suffix.lower() not in {".mov", ".mp4", ".m4v"}:
        raise ValueError("Choose a local MOV, M4V or MP4 file.")
    if abs(mic_second - system_second) < 1:
        raise ValueError("Use two non-overlapping test windows.")
    return {
        "mic_window": peak(path, mic_second),
        "system_window": peak(path, system_second),
        "scope": "First audio stream only. Signal alone cannot identify its source.",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    cli.add_argument("mic_second", type=float)
    cli.add_argument("system_second", type=float)
    try:
        print(json.dumps(check(**vars(cli.parse_args())), indent=2))
    except ValueError as exc:
        cli.error(str(exc))
    except (OSError, subprocess.SubprocessError):
        cli.error("Check the FFmpeg installation, file and first audio stream.")
