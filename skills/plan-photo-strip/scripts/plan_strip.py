"""Calculate pixel positions for a vertical screenshot strip in selection order."""

from __future__ import annotations

import argparse
import json
import re


def _dimension(n):
    if type(n) is not int or not 1 <= n <= 1000000:
        raise ValueError("Pixel dimensions must be integers between 1 and 1,000,000.")
    return n


def plan(sizes: list[list[int]], target_width: int) -> dict:
    """Place each image top to bottom. Round half up once per scaled height."""
    _dimension(target_width)
    if not isinstance(sizes, list) or not 1 <= len(sizes) <= 1000:
        raise ValueError("Supply 1 to 1,000 width and height pairs.")
    items = []
    top = 0
    for index, size in enumerate(sizes, 1):
        if not isinstance(size, (list, tuple)) or len(size) != 2:
            raise ValueError("Each size must have a width and a height.")
        width, height = map(_dimension, size)
        scaled_height = max(1, (2 * height * target_width + width) // (2 * width))
        items.append(
            {
                "input_index": index,
                "source_width": width,
                "source_height": height,
                "x": 0,
                "y": top,
                "width": target_width,
                "height": scaled_height,
                "bottom_exclusive": top + scaled_height,
                "upscaled": width < target_width,
            }
        )
        top += scaled_height
    return {"width": target_width, "height": top, "items": items}


def _parse(text):
    match = re.fullmatch(r"([0-9]{1,7})[xX×]([0-9]{1,7})", text)
    if not match:
        raise argparse.ArgumentTypeError("Use pixel sizes such as 1170x2532.")
    return list(map(int, match.groups()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--width", required=True, type=int, help="Final width in pixels"
    )
    parser.add_argument("sizes", nargs="+", type=_parse)
    args = parser.parse_args()
    try:
        print(json.dumps(plan(args.sizes, args.width), indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
