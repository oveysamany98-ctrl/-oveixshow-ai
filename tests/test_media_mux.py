import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import imageio_ffmpeg


class MediaMuxSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    def run_ffmpeg(self, args, expect_success=True):
        result = subprocess.run(
            [self.ffmpeg, "-hide_banner", *args],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        if expect_success and result.returncode != 0:
            self.fail(result.stderr[-2000:])
        return result

    def test_narration_and_persian_srt_mux_to_mp4(self):
        with tempfile.TemporaryDirectory(prefix="oveixshow-test-") as directory:
            root = Path(directory)
            video = root / "video.mp4"
            narration = root / "narration.m4a"
            subtitles = root / "captions.srt"
            output = root / "output.mp4"

            self.run_ffmpeg([
                "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25",
                "-t", "4", "-pix_fmt", "yuv420p", "-c:v", "libx264", str(video),
            ])
            self.run_ffmpeg([
                "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100",
                "-t", "4.2", "-c:a", "aac", str(narration),
            ])
            subtitles.write_text(
                "1\n00:00:00,000 --> 00:00:02,000\nسلام\n\n"
                "2\n00:00:02,000 --> 00:00:04,000\nزیرنویس فارسی\n",
                encoding="utf-8",
            )

            probe = self.run_ffmpeg(
                ["-i", str(video)],
                expect_success=False,
            )
            match = re.search(
                r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
                probe.stderr or "",
            )
            self.assertIsNotNone(match, "Could not parse source video duration.")
            hours, minutes, seconds = match.groups()
            duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)

            self.run_ffmpeg([
                "-y", "-loglevel", "error",
                "-i", str(video), "-i", str(narration), "-i", str(subtitles),
                "-map", "0:v:0", "-map", "1:a:0", "-map", "2:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-t", f"{duration:.3f}", "-c:s", "mov_text",
                "-movflags", "+faststart", str(output),
            ])

            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 1000)
            inspected = self.run_ffmpeg(
                ["-i", str(output), "-f", "null", "-"],
                expect_success=False,
            )
            info = inspected.stderr or ""
            self.assertIn("Video: h264", info)
            self.assertIn("Audio: aac", info)
            self.assertIn("Subtitle: mov_text", info)
            self.assertIn("Duration: 00:00:04.00", info)


if __name__ == "__main__":
    unittest.main()
