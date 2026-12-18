import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/plan-photo-strip/scripts/plan_strip.py"
)
spec = importlib.util.spec_from_file_location("plan_strip", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
plan = module.plan


class StripTests(unittest.TestCase):
    def test_example(self):
        with patch("builtins.open", side_effect=AssertionError):
            result = plan([[1440, 2560], [1080, 2400], [720, 1280]], 1080)
        self.assertEqual((result["width"], result["height"]), (1080, 6240))
        self.assertEqual([i["y"] for i in result["items"]], [0, 1920, 4320])
        self.assertEqual([i["upscaled"] for i in result["items"]], [False, False, True])

    def test_rounding(self):
        r = plan([(2, 5), (1000, 1), (2, 5)], 1)
        self.assertEqual([i["height"] for i in r["items"]], [3, 1, 3])
        self.assertEqual(r["height"], 7)

    def test_random_geometry(self):
        rand = random.Random(632)
        for _ in range(150):
            sizes = [
                [rand.randint(1, 2400), rand.randint(1, 3500)]
                for _ in range(rand.randint(1, 30))
            ]
            width = rand.randint(1, 2400)
            r = plan(sizes, width)
            top = 0
            self.assertEqual(len(r["items"]), len(sizes))
            for idx, (item, (w, h)) in enumerate(zip(r["items"], sizes), 1):
                self.assertEqual(item["input_index"], idx)
                self.assertEqual([item["source_width"], item["source_height"]], [w, h])
                self.assertEqual([item["x"], item["y"], item["width"]], [0, top, width])
                self.assertGreaterEqual(item["height"], 1)
                if width * h >= w:
                    self.assertLessEqual(abs(2 * (item["height"] * w - width * h)), w)
                top += item["height"]
                self.assertEqual(item["bottom_exclusive"], top)
            self.assertEqual(r["height"], top)

    def test_invalid(self):
        for sizes in [
            None,
            [],
            [(1,)],
            [(1, 1, 1)],
            [(1, 0)],
            [(1, False)],
            [(1, 1.0)],
            [[1, 1]] * 1001,
        ]:
            with self.assertRaises(ValueError):
                plan(sizes, 1)
        for width in [True, 0, -1, None, "3", 3.1, 1000001]:
            with self.assertRaises(ValueError):
                plan([[1, 1]], width)

    def test_cli(self):
        p = subprocess.run(
            [sys.executable, str(SCRIPT), "--width", "640", "1280x720", "800×600"],
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(p.stdout), plan([[1280, 720], [800, 600]], 640))


if __name__ == "__main__":
    unittest.main()
