"""Verify elapsed MOV timestamps, video selection and local path guards."""

import json
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/check-live-photo-frame/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_frame as checker  # noqa: E402


class FrameTests(unittest.TestCase):
    def test_exact_time_base(self):
        sample = [dict(duration_ts=1, time_base="1/3", duration="0.333333")]
        with patch.object(checker, "probe", return_value=sample):
            self.assertTrue(checker.check_frame("test.mov", 0)["in_range"])
            self.assertTrue(checker.check_frame("test.mov", "0.333333")["in_range"])
            self.assertFalse(checker.check_frame("test.mov", "0.333333334")["in_range"])

    def test_duration_fallback(self):
        with patch.object(checker, "probe", return_value=[dict(duration="1.25")]):
            self.assertFalse(checker.check_frame("test.mov", 1.25)["in_range"])
            self.assertTrue(checker.check_frame("test.mov", "1.2499")["in_range"])
        with patch.object(checker, "probe", return_value=[dict(duration="N/A")]):
            self.assertIsNone(checker.check_frame("test.mov", 1)["in_range"])
        with patch.object(checker, "probe", return_value=[]):
            result = checker.check_frame("test.mov", 1)
            self.assertIsNone(result["in_range"])
            self.assertFalse(result["video_track"])

    def test_invalid_times(self):
        with patch.object(checker, "probe") as probe:
            for t in (-1, "not a time", "nan", "sNaN", "Inf", None, True):
                with self.assertRaises(ValueError):
                    checker.check_frame("clip.mov", t)
            probe.assert_not_called()

    def test_local_limits(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "demo.mov"
            with path.open("wb") as stream:
                stream.truncate(checker.MAX_BYTES + 1)
            with patch.object(subprocess, "run") as run:
                for name in (
                    path,
                    "https://example.com/test.mov",
                    "still.heic",
                    "//share/test.mov",
                ):
                    with self.assertRaises(ValueError):
                        checker.check_frame(name, 0)
                run.assert_not_called()

    @unittest.skipUnless(
        which("ffmpeg") and which("ffprobe"), "FFmpeg needed to generate MOV test files"
    )
    def test_actual_mov(self):
        with tempfile.TemporaryDirectory() as temp:
            for source, video in [("color=s=64x32:r=8", True), ("anullsrc", False)]:
                file = Path(temp) / ("example " + str(video) + ".MOV")
                args = [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    source,
                    "-t",
                    "1",
                    "-c:v" if video else "-c:a",
                    "mpeg4" if video else "pcm_s16le",
                    str(file),
                ]
                subprocess.run(args, check=True)
                cmd = [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "check_frame.py"),
                    str(file),
                    "0.25",
                ]
                result = subprocess.run(cmd, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertNotIn(str(file).encode(), result.stdout)
                data = json.loads(result.stdout)
                self.assertEqual(data["video_track"], video)
                if video:
                    self.assertTrue(data["in_range"])
                    self.assertEqual(data["duration_seconds"], 1.0)
                    self.assertFalse(checker.check_frame(file, 1)["in_range"])
                else:
                    self.assertIsNone(data["in_range"])
