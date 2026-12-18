"""Use anonymous synthetic PDFs only."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/check-watermark-batch/scripts/check_batch.py"
)


class BatchTests(unittest.TestCase):
    def invoke(self, expected, *args, cwd=None):
        proc = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            text=True,
            cwd=cwd,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(proc.stderr, "")
        self.assertEqual(proc.returncode, expected, proc.stdout)
        return json.loads(proc.stdout)

    def test_full_batch(self):
        rows = [f"{i:03d}=21" for i in range(1, 301)]
        r = self.invoke(0, "--copies", "300", "--pages", "21", "--counts", *rows)
        self.assertTrue(r["counts_match"])
        self.assertEqual(r["expected_total_pages"], 6300)
        self.assertEqual(r["submitted_total_pages"], 6300)

    def test_same_total_with_duplicate(self):
        r = self.invoke(
            1,
            "--copies",
            "3",
            "--pages",
            "21",
            "--counts",
            "001=21",
            "003=21",
            "003=21",
        )
        self.assertEqual(r["submitted_total_pages"], 63)
        self.assertEqual(r["missing_ids"], ["002"])
        self.assertEqual(r["duplicate_ids"], ["003"])
        self.assertFalse(r["counts_match"])

    def test_same_total_with_wrong_lengths(self):
        r = self.invoke(
            1, "--copies", "2", "--pages", "21", "--counts", "001=20", "002=22"
        )
        self.assertEqual(
            r["wrong_page_counts"],
            [
                {"id": "001", "input": 1, "pages": 20},
                {"id": "002", "input": 2, "pages": 22},
            ],
        )

    def test_extra_and_missing(self):
        r = self.invoke(
            1, "--copies", "2", "--pages", "1", "--counts", "001=1", "003=1"
        )
        self.assertEqual(r["unexpected_ids"], ["003"])
        self.assertEqual(r["missing_ids"], ["002"])

    def test_fail_closed_without_echo(self):
        for arg in (
            "private@example.invalid",
            "../copy-001.pdf",
            "/copy-001.pdf",
            "*.pdf",
            "copy-001.pdf\n",
        ):
            r = self.invoke(2, "--copies", "1", "--pages", "1", "--files", arg)
            self.assertNotIn(arg, str(r))
        self.invoke(2, "--copies", "0", "--pages", "1", "--counts", "001=1")
        self.invoke(2, "--copies", "1", "--pages", "1", "--counts", "001=-1")

    @unittest.skipUnless(importlib.util.find_spec("pypdf"), "File mode needs pypdf")
    def test_explicit_local_files(self):
        from pypdf import PdfWriter

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for i, count in [(1, 2), (2, 1), (3, 2), (8, 2)]:
                writer = PdfWriter()
                for _ in range(count):
                    writer.add_blank_page(width=100, height=100)
                if i == 3:
                    writer.encrypt("sample")
                with (root / f"copy-{i:03d}.pdf").open("wb") as stream:
                    writer.write(stream)
            (root / "copy-004.pdf").write_bytes(b"invalid private fragment")
            (root / "copy-005.pdf").symlink_to(root / "copy-001.pdf")
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            selected = [f"copy-{i:03d}.pdf" for i in range(1, 7)]
            r = self.invoke(
                1, "--copies", "7", "--pages", "2", "--files", *selected, cwd=temp
            )
            self.assertEqual(r["missing_ids"], ["007"])
            self.assertEqual(r["unexpected_ids"], [])
            self.assertEqual(
                r["wrong_page_counts"], [{"id": "002", "input": 2, "pages": 1}]
            )
            self.assertEqual(
                [x["id"] for x in r["unreadable"]], ["003", "004", "005", "006"]
            )
            self.assertIsNone(r["submitted_total_pages"])
            self.assertNotIn("private fragment", str(r))
            self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir()})
            r = self.invoke(
                0, "--copies", "1", "--pages", "2", "--files", "copy-001.pdf", cwd=temp
            )
            self.assertTrue(r["counts_match"])


if __name__ == "__main__":
    unittest.main()
