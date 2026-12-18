"""Read color tags on two local MOV or MP4 files. Requires Python 3 and FFprobe."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

REFERENCE = "https://justcompress.online/hdr-video-checker/#tag-test"
FIELDS = "codec_name,pix_fmt,color_range,color_space,color_transfer,color_primaries"


def classify(transfer, dolby):
    if transfer in ("arib-std-b67", "smpte2084"):
        state = "hdr"
    elif transfer in ("bt709", "smpte170m", "iec61966-2-1", "bt470bg"):
        state = "mixed" if dolby else "sdr"
    else:
        state = "hdr" if dolby else "unknown"
    return state


def inspect(path):
    if path.suffix.lower() not in {".mp4", ".mov", ".m4v"} or not path.is_file():
        raise ValueError
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-select_streams",
            "V:0",
            "-show_entries",
            "stream=" + FIELDS + ":stream_side_data=side_data_type",
            "-of",
            "json",
            str(path.resolve(strict=True)),
        ],
        timeout=45,
        capture_output=True,
        check=True,
    )
    stream = json.loads(proc.stdout)["streams"][0]
    tags = {k: stream.get(k) for k in FIELDS.split(",")}
    transfer = tags["color_transfer"]
    dolby = any(
        "DOVI" in item.get("side_data_type", "").upper()
        for item in stream.get("side_data_list", [])
    )
    state = classify(transfer, dolby)
    return dict(signal=state, dolby_vision_config=dolby, **tags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    try:
        original, export = inspect(args.original), inspect(args.export)
    except (OSError, ValueError, IndexError, KeyError, subprocess.SubprocessError):
        print(json.dumps({"error": "Check FFprobe and both local video files."}))
        return 2
    print(
        json.dumps(
            {
                "original": original,
                "export": export,
                "changed_fields": [k for k in original if original[k] != export[k]],
                "scope": "First video stream only. Tags cannot verify tone mapping or picture quality.",
                "reference": REFERENCE,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
