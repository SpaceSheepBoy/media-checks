"""Generate small local fixtures to verify real PNG transparency."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/check-png-alpha/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_png as checker  # noqa: E402


class PngTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "sample file.png"

    def test_exact_counts(self):
        im = Image.new("RGBA", (4, 1))
        im.putdata([(1, 2, 3, a) for a in (0, 1, 254, 255)])
        im.save(self.file)
        before = self.file.read_bytes()
        result = checker.inspect_png(self.file)
        self.assertTrue(result["uses_transparency"])
        self.assertEqual(result["transparent"], {"pixels": 1, "percent": 25})
        self.assertEqual(result["partially_transparent"], {"pixels": 2, "percent": 50})
        self.assertEqual(result["opaque"], {"pixels": 1, "percent": 25})
        self.assertEqual(before, self.file.read_bytes())

    def test_alpha_channel_can_be_opaque(self):
        for mode in ("RGB", "L", "RGBA", "LA"):
            Image.new(mode, (3, 1), "white").save(self.file)
            data = checker.inspect_png(self.file)
            self.assertEqual(data["alpha_channel"], "A" in mode)
            self.assertFalse(data["uses_transparency"])
            self.assertEqual(data["opaque"]["pixels"], 3)

    def test_palette(self):
        im = Image.new("P", (3, 1))
        im.putpalette([0, 0, 0, 255, 255, 255, 50, 45, 92])
        im.putdata([0, 1, 2])
        im.save(self.file, bits=2, transparency=bytes([0, 128, 255]))
        data = checker.inspect_png(self.file)
        self.assertFalse(data["alpha_channel"])
        self.assertTrue(data["transparency_chunk"])
        for name in ("transparent", "partially_transparent", "opaque"):
            self.assertEqual(data[name]["pixels"], 1)

    def test_color_key(self):
        im = Image.new("RGB", (2, 1), "red")
        im.putpixel((0, 0), (255, 255, 255))
        im.save(self.file, transparency=(255, 255, 255))
        self.assertEqual(checker.inspect_png(self.file)["transparent"]["pixels"], 1)

    def test_limits(self):
        for size in [(20001, 1), (5001, 5000)]:
            data = (
                checker.SIGNATURE
                + checker.struct.pack(">IIBB", *size, 8, 6)
                + bytes(20)
            )
            self.file.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "megapixels"):
                checker.inspect_png(self.file)
        with self.file.open("wb") as stream:
            stream.truncate(checker.MAX_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "32 MiB"):
            checker.inspect_png(self.file)

    def test_unsupported(self):
        for name in (
            "https://example.com/image.png",
            "//server/share/test.png",
            self.file,
        ):
            with self.assertRaises(ValueError):
                checker.inspect_png(name)
        im = Image.new("RGB", (2, 1), "red")
        im.save(self.file, format="JPEG")
        with self.assertRaisesRegex(ValueError, "header"):
            checker.inspect_png(self.file)
        im.save(
            self.file, save_all=True, append_images=[Image.new("RGB", (2, 1), "blue")]
        )
        with self.assertRaisesRegex(ValueError, "APNG"):
            checker.inspect_png(self.file)
        Image.new("I;16", (1, 1)).save(self.file)
        with self.assertRaisesRegex(ValueError, "bit"):
            checker.inspect_png(self.file)
        im.save(self.file)
        self.file.write_bytes(self.file.read_bytes()[:40])
        with self.assertRaises(ValueError):
            checker.inspect_png(self.file)

    def test_cli(self):
        Image.new("RGBA", (1, 1)).save(self.file)
        cmd = [sys.executable, "-B", str(SCRIPTS / "check_png.py")]
        result = subprocess.run(cmd + [str(self.file)], capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertNotIn(str(self.file).encode(), result.stdout)
        self.assertEqual(json.loads(result.stdout)["transparent"]["percent"], 100)
        bad = subprocess.run(
            cmd + ["https://example.com/test.png"], capture_output=True
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("error", json.loads(bad.stdout))


if __name__ == "__main__":
    unittest.main()
