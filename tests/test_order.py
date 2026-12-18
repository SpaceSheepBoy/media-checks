import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/check-scan-order/scripts/check_order.py"
)
spec = importlib.util.spec_from_file_location("check_order", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
plan = module.plan


class OrderTests(unittest.TestCase):
    def test_numeric(self):
        names = ["Page 1.pdf", "page 10.pdf", "Page 2.PDF"]
        with patch("builtins.open", side_effect=AssertionError):
            result = plan(names)
        self.assertEqual(names[1], "page 10.pdf")
        self.assertEqual(result["input_indices"], [1, 3, 2])
        self.assertEqual(result["sorted_names"], [names[0], names[2], names[1]])
        self.assertEqual(
            result["missing_ranges"],
            [{"from": 3, "to": 9, "after_index": 3, "before_index": 2}],
        )

    def test_duplicates(self):
        r = plan(["a02.pdf", "A2.pdf", "a1.pdf", "a02.pdf"])
        self.assertTrue(r["needs_review"])
        self.assertEqual(r["input_indices"], [3, 1, 2, 4])
        self.assertEqual(
            r["duplicate_numbers"], [{"number": 2, "input_indices": [1, 2, 4]}]
        )

    def test_ambiguity(self):
        r = plan(["a1.pdf", "b3.pdf", "cover.pdf", "2026-01-02.pdf"])
        self.assertEqual(r["missing_ranges"], [])
        self.assertEqual(r["unnumbered_indices"], [3])
        self.assertEqual(r["multiple_number_indices"], [4])
        self.assertIn("mixed_name_patterns", r["reasons"])

    def test_large_gap(self):
        r = plan(["1.pdf", "999999999999999999.pdf"])
        self.assertEqual(len(r["missing_ranges"]), 1)
        self.assertEqual(r["missing_ranges"][0]["to"], 999999999999999998)

    def test_fullwidth(self):
        r = plan(["第２页.pdf", "第１页.pdf"])
        self.assertEqual(r["input_indices"], [2, 1])
        self.assertFalse(r["needs_review"])

    def test_invalid(self):
        for names in (
            None,
            "1.pdf",
            [],
            [False],
            [".pdf"],
            ["a.png"],
            ["a/b.pdf"],
            ["..\\a.pdf"],
            ["https://example.org/a.pdf"],
            ["file:a.pdf"],
            ["a\0.pdf"],
            ["\u202eb.pdf"],
            ["9" * 19 + ".pdf"],
            ["x.pdf"] * 2001,
        ):
            with self.subTest(case=str(names)[:24]):
                with self.assertRaises(ValueError):
                    plan(names)

    def test_cli(self):
        names = ["-1.pdf", "-2.pdf"]
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--", *names],
            check=True,
            text=True,
            capture_output=True,
        )
        self.assertEqual(json.loads(result.stdout), plan(names))


if __name__ == "__main__":
    unittest.main()
