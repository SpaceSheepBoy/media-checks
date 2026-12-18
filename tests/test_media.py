from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

root = Path(__file__).resolve().parents[1] / "skills"


def run(skill, script, *args):
    return subprocess.run(
        [sys.executable, "-B", str(root / skill / "scripts" / script), *map(str, args)],
        capture_output=True,
        text=True,
        timeout=30,
    )


class Checks(unittest.TestCase):
    def test_audio_budget(self):
        for seconds, mb in [(600, 10), (10, 100), (3600, 1)]:
            data = json.loads(
                run("plan-audio-size", "audio_size.py", seconds, mb).stdout
            )
            if data["candidate_kbps"] is not None:
                self.assertLessEqual(data["estimated_stream_bytes"], mb * 950000)
            else:
                self.assertLess(data["budget_kbps"], 32)
        self.assertNotEqual(
            run("plan-audio-size", "audio_size.py", "NaN", 10).returncode, 0
        )

    def test_drift(self):
        for v1, a1, v2, a2 in [(2, 1.8, 602, 602.1), (8, 11, 38, 40), (3, 2, 13, 12)]:
            data = json.loads(
                run("check-audio-sync", "audio_sync.py", v1, a1, v2, a2).stdout
            )
            for x, y in [(a1, v1), (a2, v2)]:
                self.assertAlmostEqual(
                    x / data["audio_speed_ratio_if_linear"]
                    + data["shift_seconds_after_speed_change"],
                    y,
                    places=5,
                )

    def test_bad_path(self):
        self.assertEqual(
            run(
                "check-hdr-export", "compare.py", "no-file.mov", "other.mp4"
            ).returncode,
            2,
        )
        self.assertEqual(
            run(
                "check-recording-audio",
                "check_audio.py",
                "https://example.com/a.mp4",
                0,
                2,
            ).returncode,
            2,
        )

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed"
    )
    def test_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "recording with spaces.mov"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=size=64x64:duration=4",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=440:duration=4",
                    "-af",
                    "volume=enable=gte(t\\,2):volume=0",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-x264-params",
                    "colorprim=bt709:transfer=bt709:colormatrix=bt709",
                    "-colorspace",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-c:a",
                    "pcm_s16le",
                    str(path),
                ],
                check=True,
            )
            data = json.loads(
                run("check-recording-audio", "check_audio.py", path, 0, 2.5).stdout
            )
            self.assertFalse(data["mic_window"]["digital_silence"])
            self.assertTrue(data["system_window"]["digital_silence"])
            hdr = json.loads(run("check-hdr-export", "compare.py", path, path).stdout)
            self.assertEqual(hdr["original"]["signal"], "sdr")
            self.assertEqual(hdr["changed_fields"], [])
            self.assertNotIn(str(path), json.dumps(hdr))
