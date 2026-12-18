"""Verify actual JPEG decoding, orientation and type rejection."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/verify-jpeg-copy/scripts"
sys.path.insert(0, str(SCRIPTS))
import verify_jpeg as checker  # noqa: E402


class JpegTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "my copy.jpg"

    def test_decode(self):
        Image.new("RGB", (80, 50), "blue").save(self.file)
        before = self.file.read_bytes()
        result = checker.verify_jpeg(self.file)
        self.assertTrue(result["jpeg_decoded"])
        self.assertIsNone(result["orientation_tag"])
        self.assertEqual(result["encoded_px"], result["display_px"])
        self.assertEqual(before, self.file.read_bytes())

    def test_orientations(self):
        for tag in range(1, 10):
            im = Image.new("RGB", (80, 50))
            exif = im.getexif()
            exif[274] = tag
            im.save(self.file, exif=exif)
            result = checker.verify_jpeg(self.file)
            expected = (50, 80) if tag >= 5 else (80, 50)
            if tag == 9:
                self.assertIsNone(result["display_px"])
            else:
                self.assertEqual(
                    result["display_px"], dict(width=expected[0], height=expected[1])
                )

    def test_renamed_and_truncated(self):
        self.file.write_bytes(b"\x00\x00\x00\x18ftypheic" + bytes(16))
        with self.assertRaisesRegex(ValueError, "HEIC"):
            checker.verify_jpeg(self.file)
        Image.new("RGB", (40, 30)).save(self.file, format="PNG")
        with self.assertRaisesRegex(ValueError, "signature"):
            checker.verify_jpeg(self.file)
        Image.new("RGB", (300, 200)).save(self.file)
        self.file.write_bytes(self.file.read_bytes()[:-100])
        with self.assertRaises(ValueError):
            checker.verify_jpeg(self.file)

    def test_local_limits(self):
        with self.assertRaises(ValueError):
            checker.verify_jpeg("https://example.com/image.jpg")
        with self.file.open("wb") as stream:
            stream.truncate(checker.MAX_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "32 MiB"):
            checker.verify_jpeg(self.file)
        Image.new("RGB", (20001, 1)).save(self.file)
        with self.assertRaisesRegex(ValueError, "megapixels"):
            checker.verify_jpeg(self.file)

    def test_cli(self):
        Image.new("RGB", (80, 50)).save(self.file)
        cmd = [sys.executable, "-B", str(SCRIPTS / "verify_jpeg.py"), str(self.file)]
        result = subprocess.run(cmd, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertTrue(json.loads(result.stdout)["jpeg_decoded"])
        self.assertNotIn(str(self.file).encode(), result.stdout)
        self.file.write_bytes(b"\xff\xd8\xff")
        failed = subprocess.run(cmd, capture_output=True)
        self.assertEqual(failed.returncode, 2)
        self.assertIn("error", json.loads(failed.stdout))
