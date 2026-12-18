"""Offline behavior checks for the photo print skill."""

import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/check-print-size/scripts"
sys.path.insert(0, str(SCRIPTS))
from check_print import assess  # noqa: E402


class PrintTests(unittest.TestCase):
    def test_group_photo(self):
        data = assess(3600, 2400, 10, 8)
        self.assertEqual(data["required_px"], {"width": 3000, "height": 2400})
        self.assertFalse(data["aspect_match"])
        self.assertEqual(data["fill"]["effective_ppi"], 300)
        self.assertEqual(data["fit"]["effective_ppi"], 360)
        crop = data["fill"]["crop_px_per_side"]
        self.assertEqual(crop, dict(left=300, right=300, top=0, bottom=0))
        self.assertAlmostEqual(
            data["fit"]["border_per_side"]["bottom"], 2 / 3, places=5
        )

    def test_one_photo_two_sizes(self):
        small = assess(2400, 3600, 4, 6)
        large = assess(2400, 3600, 8, 10)
        self.assertTrue(small["aspect_match"])
        self.assertFalse(large["aspect_match"])
        self.assertFalse(any(small["fill"]["crop_px_per_side"].values()))
        self.assertEqual(large["fill"]["crop_px_per_side"]["top"], 300)

    def test_metric_matches_inches(self):
        inch = assess(2400, 3600, 8, 10)
        metric = assess(2400, 3600, 20.32, 25.4, "cm")
        self.assertEqual(inch["required_px"], metric["required_px"])
        self.assertEqual(inch["fill"], metric["fill"])
        self.assertAlmostEqual(
            metric["fit"]["border_per_side"]["left"], 2.54 * 2 / 3, 5
        )
        self.assertEqual(
            assess(1, 1, 21, 29.7, "cm")["required_px"], {"width": 2481, "height": 3508}
        )

    def test_exact_threshold(self):
        self.assertTrue(assess(1200, 1800, 4, 6)["fill"]["meets_target_ppi"])
        data = assess(1199, 1800, 4, 6)
        self.assertFalse(data["fill"]["meets_target_ppi"])
        self.assertTrue(data["fit"]["meets_target_ppi"])
        self.assertFalse(assess(100, 100, 4, 6)["fit"]["meets_target_ppi"])
        self.assertTrue(assess(100, 100, 4, 4, ppi=25)["fill"]["meets_target_ppi"])

    def test_invalid_input(self):
        for args in [
            (False, 1, 1, 1),
            (10.2, 1, 1, 1),
            (1, 0, 1, 1),
            (1, 1, -3, 4),
            (1, 1, 2, 4, "mm"),
            (1, 1, 1, 1, "in", 0),
            (1, 1, float("inf"), 2),
            (1, 1, 2, float("nan")),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                assess(*args)

    def test_geometry_invariants(self):
        rng = random.Random(681)
        for _ in range(500):
            x, y = rng.randint(1, 9000), rng.randint(1, 9000)
            w, h = rng.randint(1, 100), rng.randint(1, 100)
            result = assess(x, y, w, h)
            fill, fit = result["fill"], result["fit"]
            crop, border = fill["crop_px_per_side"], fit["border_per_side"]
            self.assertLessEqual(fill["effective_ppi"], fit["effective_ppi"])
            self.assertGreaterEqual(min(*crop.values(), *border.values()), 0)
            self.assertEqual(min(crop.values()), 0)
            self.assertEqual(min(border.values()), 0)
            self.assertEqual(fill["meets_target_ppi"], x >= 300 * w and y >= 300 * h)
            self.assertEqual(fit["meets_target_ppi"], x >= 300 * w or y >= 300 * h)
            self.assertAlmostEqual(
                x - 2 * crop["left"], w * min(x / w, y / h), delta=0.000002
            )
            self.assertAlmostEqual(
                h - 2 * border["top"], y / max(x / w, y / h), delta=0.000002
            )

    def test_cli_json(self):
        command = [sys.executable, "-B", str(SCRIPTS / "check_print.py")]
        result = subprocess.run(
            command + ["3600", "2400", "10", "8"], capture_output=True
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), assess(3600, 2400, 10, 8))
        for bad in [["100", "100", "0", "4"], ["oops"]]:
            result = subprocess.run(command + bad, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("error", json.loads(result.stdout))


if __name__ == "__main__":
    unittest.main()
