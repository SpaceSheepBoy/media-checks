"""Measure transparency in one local static PNG. Requires Pillow."""

from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import zlib

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 25_000_000
MAX_SIDE = 20_000
SIGNATURE = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def inspect_png(filename):
    """Report exact alpha counts without retaining names, metadata or image data."""
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError(
            "This check requires a local Python environment with Pillow."
        ) from error
    name = str(filename)
    if "://" in name or name.startswith(("//", "\\\\")):
        raise ValueError("Use a local file path.")
    path = Path(name)
    try:
        if path.suffix.lower() != ".png" or not path.is_file():
            raise ValueError("Choose a local .png file.")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    except OSError as error:
        raise ValueError("Cannot read the local file.") from error
    if len(data) > MAX_BYTES:
        raise ValueError("PNG exceeds 32 MiB.")
    if len(data) < 33 or not data.startswith(SIGNATURE):
        raise ValueError("The file does not have a PNG header.")
    width, height, depth, color = struct.unpack_from(">IIBB", data, 16)
    total = width * height
    if not total or total > MAX_PIXELS or max(width, height) > MAX_SIDE:
        raise ValueError(
            "PNG exceeds 25 megapixels or 20000 pixels on one side, or has invalid dimensions."
        )
    if depth != 8 and not (color == 3 and depth in (1, 2, 4)):
        raise ValueError(
            "Use 8-bit samples or an indexed PNG. Other bit depths are unsupported."
        )

    try:
        with Image.open(BytesIO(data), formats=["PNG"]) as image:
            if (
                getattr(image, "is_animated", False)
                or image.get_format_mimetype() == "image/apng"
            ):
                raise ValueError("Use a static PNG. APNG is unsupported.")
            image.verify()
        with Image.open(BytesIO(data), formats=["PNG"]) as image:
            has_alpha = "A" in image.getbands()
            has_trns = "transparency" in image.info
            counts = image.convert("RGBA").getchannel("A").histogram()
    except (
        OSError,
        SyntaxError,
        EOFError,
        struct.error,
        zlib.error,
        IndexError,
        Image.DecompressionBombError,
    ) as error:
        raise ValueError("Cannot decode this PNG. Check the original file.") from error

    def bucket(n):
        return {"pixels": n, "percent": round(100 * n / total, 8)}

    return {
        "width": width,
        "height": height,
        "total_pixels": total,
        "alpha_channel": has_alpha,
        "transparency_chunk": has_trns,
        "uses_transparency": counts[255] < total,
        "transparent": bucket(counts[0]),
        "partially_transparent": bucket(sum(counts[1:255])),
        "opaque": bucket(counts[255]),
    }


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("Supply one local PNG path.")
        print(json.dumps(inspect_png(args[0]), indent=2))
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
