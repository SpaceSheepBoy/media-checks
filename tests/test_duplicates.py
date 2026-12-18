import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/check-exact-duplicates/scripts/check_duplicates.py"
)
spec = importlib.util.spec_from_file_location("check_duplicates", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def box(kind, data):
    return (len(data) + 8).to_bytes(4, "big") + kind + data


def sample(data, handler=b"vide"):
    # A minimal structural fixture. The checker reads the handler without decoding frames.
    media = box(b"hdlr", bytes(8) + handler)
    return box(b"moov", box(b"trak", box(b"mdia", media))) + box(b"mdat", data)


class DuplicateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a, self.b, self.c = (self.root / p for p in ["a.mov", "b.mp4", "c.M4V"])
        for path, data in zip((self.a, self.b, self.c), (b"abc", b"abc", b"abd")):
            path.write_bytes(sample(data))

    def test_alias_and_copy(self):
        link = self.root / "hard.mov"
        os.link(self.a, link)
        paths = [self.a, link, self.b, self.a, self.c]
        before = [p.read_bytes() for p in paths]
        result = module.check(paths)
        self.assertEqual(result["distinct_file_count"], 3)
        self.assertEqual(result["same_file_references"], [[1, 2, 4]])
        self.assertEqual(
            result["exact_duplicates"],
            [{"input_indices": [1, 3], "bytes_per_file": len(before[0])}],
        )
        self.assertEqual([p.read_bytes() for p in paths], before)

    def test_digest_collision_and_chunking(self):
        with (
            patch.object(module, "_digest", return_value=b"same"),
            patch.object(module, "BLOCK", 7),
        ):
            result = module.check([self.a, self.c, self.b])
        self.assertEqual(result["exact_duplicates"][0]["input_indices"], [1, 3])

    def test_size_filter(self):
        self.b.write_bytes(sample(b"abcd"))
        with patch.object(module, "_digest", side_effect=AssertionError):
            result = module.check([self.a, self.b])
        self.assertEqual(result["exact_duplicates"], [])

    def test_changed_during_run(self):
        def replace(stream, size):
            self.c.replace(self.a)
            return b"fake"

        with patch.object(module, "_digest", side_effect=replace):
            with self.assertRaises(ValueError):
                module.check([self.a, self.b])

    def test_invalid(self):
        link = self.root / "soft.mp4"
        link.symlink_to(self.a)
        folder = self.root / "folder.mp4"
        folder.mkdir()
        for value in [
            folder,
            link,
            "https://example.com/a.mp4",
            "/dev/null",
            "file:///tmp/x.mov",
            "absent.mp4",
            "abc.txt",
            None,
        ]:
            with self.subTest(case=value), self.assertRaises(ValueError):
                module.check([self.a, value])
        for data in [b"", b"bad", sample(b"audio", b"soun"), box(b"moov", b"")]:
            self.b.write_bytes(data)
            with self.assertRaises(ValueError):
                module.check([self.a, self.b])
        for args in [None, [], [self.a], [self.a] * 65]:
            with self.assertRaises(ValueError):
                module.check(args)

    def test_cli_no_paths(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--", str(self.a), str(self.b)],
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertNotIn(str(self.root), result.stdout)
        self.assertEqual(json.loads(result.stdout), module.check([self.a, self.b]))


if __name__ == "__main__":
    unittest.main()
