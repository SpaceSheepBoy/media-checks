"""Check an elapsed time against the first video track in a local companion MOV."""

from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys

MAX_BYTES = 512 * 1024 * 1024


def probe(filename):
    name = str(filename)
    if "://" in name or name.startswith(("//", "\\\\")):
        raise ValueError("Use a local companion MOV path.")
    path = Path(name)
    try:
        if path.suffix.lower() != ".mov" or not path.is_file():
            raise ValueError("Select an exported companion MOV file.")
        if not 0 < path.stat().st_size <= MAX_BYTES:
            raise ValueError("The MOV must be nonempty and at most 512 MiB.")
        command = [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-enable_drefs",
            "0",
            "-use_absolute_path",
            "0",
            "-select_streams",
            "V:0",
            "-show_entries",
            "stream=index,codec_type,codec_name,width,height,duration_ts,time_base,duration",
            "-of",
            "json",
            str(path.resolve(strict=True)),
        ]
        run = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=True,
        )
        return json.loads(run.stdout)["streams"]
    except FileNotFoundError as exc:
        raise ValueError(
            "Check the selected file and local FFprobe installation."
        ) from exc
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        raise ValueError("FFprobe could not inspect the selected MOV.") from exc


def _duration(track):
    try:
        duration = int(track["duration_ts"]) * Fraction(track["time_base"])
        if duration > 0:
            return duration
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        pass
    try:
        duration = Fraction(track["duration"])
        if duration > 0:
            return duration
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        pass
    return None


def check_frame(filename, seconds):
    try:
        elapsed = Decimal(str(seconds))
    except InvalidOperation as exc:
        raise ValueError(
            "Give elapsed seconds as a nonnegative decimal number."
        ) from exc
    if (
        not elapsed.is_finite()
        or elapsed < 0
        or elapsed > 86400
        or elapsed.as_tuple().exponent < -9
    ):
        raise ValueError(
            "Use elapsed seconds from 0 to 86400 with at most nine decimal places."
        )
    tracks = probe(filename)
    result = {
        "video_track": bool(tracks),
        "elapsed_seconds": float(elapsed),
        "duration_seconds": None,
        "in_range": None,
        "scope": "First video track only. Apple pairing, frame availability and photo quality remain unverified.",
    }
    if tracks:
        track = tracks[0]
        duration = _duration(track)
        result.update(
            stream_index=track.get("index"),
            codec=track.get("codec_name"),
            encoded_px={"width": track.get("width"), "height": track.get("height")},
        )
        if duration is not None:
            result.update(
                duration_seconds=float(duration), in_range=Fraction(elapsed) < duration
            )
    return result


def main(args):
    try:
        if len(args) != 2:
            raise ValueError("Supply a local companion MOV and elapsed seconds.")
        print(json.dumps(check_frame(*args), indent=2))
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
