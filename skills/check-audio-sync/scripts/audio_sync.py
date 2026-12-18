"""Compare two matching transients on a camera and an external recorder."""

import argparse
import json
from math import isfinite


def check_audio_sync(
    video_start: float, audio_start: float, video_end: float, audio_end: float
) -> dict[str, object]:
    """Times are in seconds. Use identical events near the beginning and end of both tracks."""
    marks = video_start, audio_start, video_end, audio_end
    if not all(
        type(v) in (float, int) and isfinite(v) and 0 <= v <= 1e9 for v in marks
    ):
        raise ValueError("Use nonnegative timestamps in seconds.")
    span_v = video_end - video_start
    span_a = audio_end - audio_start
    if min(span_v, span_a) < 0.001:
        raise ValueError("Use two distinct, increasing markers on each track.")
    speed = span_a / span_v
    return {
        "initial_shift_seconds": round(video_start - audio_start, 6),
        "residual_late_ms_after_shift": round(1000 * (span_a - span_v), 4),
        "audio_speed_ratio_if_linear": round(speed, 10),
        "shift_seconds_after_speed_change": round(video_start - audio_start / speed, 6),
        "note": "Positive shift delays audio. Choose shift alone or speed then its own shift. Check a third marker in the middle.",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("video_start", "audio_start", "video_end", "audio_end"):
        cli.add_argument(key, type=float)
    try:
        print(json.dumps(check_audio_sync(**vars(cli.parse_args())), indent=2))
    except ValueError as exc:
        cli.error(str(exc))
