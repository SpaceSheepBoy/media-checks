"""Decode the pixels of one local JPEG and report EXIF-aware dimensions."""

from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 50_000_000
MAX_SIDE = 20_000
ORIENTATION = {
    1: "normal",
    2: "mirror horizontally",
    3: "rotate 180 degrees",
    4: "mirror vertically",
    5: "transpose across the main diagonal",
    6: "rotate 90 degrees clockwise",
    7: "transpose across the opposite diagonal",
    8: "rotate 90 degrees counterclockwise",
}


def verify_jpeg(filename):
    try:
        from PIL import Image, ImageFile
    except ImportError as exc:
        raise ValueError(
            "This check requires a local Python environment with Pillow."
        ) from exc
    if ImageFile.LOAD_TRUNCATED_IMAGES:
        raise ValueError(
            "Use a fresh Python process with truncated image loading disabled."
        )
    name = str(filename)
    if "://" in name or name.startswith(("//", "\\\\")):
        raise ValueError("Choose a local JPEG file.")
    path = Path(name)
    try:
        if not path.is_file():
            raise ValueError("Choose a local JPEG file.")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ValueError("Cannot read the local file.") from exc
    if len(data) > MAX_BYTES:
        raise ValueError("The file exceeds 32 MiB.")
    if not data.startswith(b"\xff\xd8\xff"):
        raise ValueError(
            "Missing JPEG signature. Renaming a HEIC file cannot convert it."
        )

    with warnings.catch_warnings(record=True) as issues:
        warnings.simplefilter("always")
        try:
            image = Image.open(BytesIO(data), formats=["JPEG"])
        except (
            OSError,
            ValueError,
            SyntaxError,
            EOFError,
            IndexError,
            Image.DecompressionBombError,
        ) as exc:
            raise ValueError("Cannot open the claimed JPEG.") from exc
        with image:
            if image.format != "JPEG":
                raise ValueError("Choose a single JPEG image.")
            w, h = image.size
            if max(w, h) > MAX_SIDE or w * h > MAX_PIXELS:
                raise ValueError(
                    "JPEG exceeds 50 megapixels or 20000 pixels on one side."
                )
            try:
                image.load()
                orientation = image.getexif().get(274)
            except (
                OSError,
                ValueError,
                SyntaxError,
                EOFError,
                IndexError,
                TypeError,
            ) as exc:
                raise ValueError(
                    "JPEG pixels or EXIF data could not be decoded."
                ) from exc

    valid = (
        orientation is None or type(orientation) is int and orientation in ORIENTATION
    )
    description = "no orientation tag"
    if not valid or issues:
        description = "unverified orientation or decoder warning"
    elif orientation is not None:
        description = ORIENTATION[orientation]
    dw, dh = (h, w) if orientation in (5, 6, 7, 8) else (w, h)
    return {
        "jpeg_decoded": True,
        "encoded_px": {"width": w, "height": h},
        "orientation_tag": orientation if valid else None,
        "display_transform": description,
        "display_px": {"width": dw, "height": dh} if valid and not issues else None,
        "decoder_warning": bool(issues),
        "scope": "Decoded the primary image. This does not verify HDR, color, sharpness or metadata preservation.",
    }


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("Supply the local path of one JPEG copy.")
        result = verify_jpeg(args[0])
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
