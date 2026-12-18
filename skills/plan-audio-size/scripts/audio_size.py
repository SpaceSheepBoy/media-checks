"""Plan a lossy audio export against an upload limit."""

import argparse
import json
from math import floor, isfinite


def plan_audio_size(
    duration_seconds: float, max_mb: float, reserve_percent: float = 5
) -> dict[str, object]:
    """Budget decimal MB for one audio stream. Leave room for metadata and rate variation."""
    for x in (duration_seconds, max_mb, reserve_percent):
        if type(x) not in (int, float) or not isfinite(x):
            raise ValueError("Use finite numbers.")
    if not (
        0.001 <= duration_seconds <= 1e9
        and 0.000001 <= max_mb <= 1e9
        and 0 <= reserve_percent < 100
    ):
        raise ValueError(
            "Check duration, decimal MB and reserve (0 to less than 100%)."
        )
    limit = floor(max_mb * 1_000_000)
    budget = floor(limit * (100 - reserve_percent) / 100)
    ceiling = floor(budget * 8 / duration_seconds / 1000)
    common = [32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
    choice = max((x for x in common if x <= ceiling), default=None)
    return {
        "limit_bytes": limit,
        "reserved_bytes": limit - budget,
        "budget_kbps": ceiling,
        "candidate_kbps": choice,
        "estimated_stream_bytes": round(choice * 125 * duration_seconds)
        if choice
        else None,
        "next": "Check the actual file size and listen before sending."
        if choice
        else "No candidate at 32 kbps or above. Split the clip or raise the limit.",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("duration_seconds", type=float)
    cli.add_argument("max_mb", type=float)
    cli.add_argument("--reserve-percent", type=float, default=5)
    try:
        print(json.dumps(plan_audio_size(**vars(cli.parse_args())), indent=2))
    except ValueError as exc:
        cli.error(str(exc))
