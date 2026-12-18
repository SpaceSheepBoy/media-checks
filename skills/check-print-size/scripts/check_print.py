"""Estimate print resolution, center crop and margins from dimensions only."""

import argparse
from fractions import Fraction
import json
from math import ceil, isfinite


def _positive(value, label, integer=False):
    if type(value) not in (int, float) or (integer and type(value) is not int):
        kind = "integer" if integer else "number"
        raise ValueError(f"{label} must be a positive {kind}.")
    if value <= 0 or (type(value) is float and not isfinite(value)):
        raise ValueError(f"{label} must be positive and finite.")


def _sides(horizontal, vertical):
    x, y = round(float(horizontal), 6), round(float(vertical), 6)
    return {"left": x, "right": x, "top": y, "bottom": y}


def assess(
    width_px: int,
    height_px: int,
    width: float,
    height: float,
    unit: str = "in",
    ppi: int = 300,
) -> dict:
    """Compare centered fill and fit without rotation, stretching or upsampling."""
    _positive(width_px, "width_px", integer=True)
    _positive(height_px, "height_px", integer=True)
    _positive(width, "width")
    _positive(height, "height")
    _positive(ppi, "ppi", integer=True)
    if unit not in ("in", "cm"):
        raise ValueError("unit must be in or cm.")

    # Use exact decimal ratios for boundary checks, including centimeters.
    scale = Fraction(254, 100) if unit == "cm" else 1
    w, h = Fraction(str(width)) / scale, Fraction(str(height)) / scale
    x, y = width_px / w, height_px / h
    fill, fit = min(x, y), max(x, y)

    try:
        return {
            "source_px": {"width": width_px, "height": height_px},
            "print_size": {"width": width, "height": height},
            "unit": unit,
            "target_ppi": ppi,
            "required_px": {"width": ceil(w * ppi), "height": ceil(h * ppi)},
            "aspect_match": x == y,
            "fill": {
                "effective_ppi": round(float(fill), 6),
                "meets_target_ppi": fill >= ppi,
                "crop_px_per_side": _sides(
                    (width_px - w * fill) / 2, (height_px - h * fill) / 2
                ),
            },
            "fit": {
                "effective_ppi": round(float(fit), 6),
                "meets_target_ppi": fit >= ppi,
                "border_per_side": _sides(
                    (w - width_px / fit) * scale / 2,
                    (h - height_px / fit) * scale / 2,
                ),
            },
            "limits": (
                "Crop values are ideal source pixels. Borders use the print unit. "
                "Check the actual subject placement and any extra printer trim. "
                "Resolution alone cannot establish sharpness."
            ),
        }
    except OverflowError as exc:
        raise ValueError("Dimensions exceed the numeric range.") from exc


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = _Parser(description=__doc__)
    parser.add_argument("width_px", type=int)
    parser.add_argument("height_px", type=int)
    parser.add_argument("width", type=float)
    parser.add_argument("height", type=float)
    parser.add_argument("--unit", default="in", choices=("in", "cm"))
    parser.add_argument("--ppi", type=int, default=300)
    try:
        result = assess(**vars(parser.parse_args()))
        print(json.dumps(result, indent=2, allow_nan=False))
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
