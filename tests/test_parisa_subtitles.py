import unittest

from parisa_subtitles import build_parisa_srt
from subtitle_timing import parse_subtitle_timestamps


class ParisaSubtitleTests(unittest.TestCase):
    def test_captions_follow_real_chunk_durations_and_skip_logo_interval(self):
        srt = build_parisa_srt(
            [
                {"text": "سلام بچه‌ها.", "duration_seconds": 0.8, "gap_after_seconds": 0.1},
                {"text": "من پریسا هستم.", "duration_seconds": 0.7, "gap_after_seconds": 0.1},
            ],
            [
                {"text": "امروز با هم شروع می‌کنیم.", "duration_seconds": 1.2, "gap_after_seconds": 0.1},
                {"text": "تا پایان همراه من باشید.", "duration_seconds": 1.0, "gap_after_seconds": 0.0},
            ],
            intro_duration_seconds=2.0,
            logo_duration_seconds=8.04,
            audio_duration_seconds=12.5,
        )
        cues = parse_subtitle_timestamps(srt, 12.5)
        self.assertEqual(len(cues), 4)
        self.assertAlmostEqual(cues[0]["start_seconds"], 0.0)
        self.assertAlmostEqual(cues[0]["end_seconds"], 0.8)
        self.assertAlmostEqual(cues[1]["start_seconds"], 0.9)
        self.assertAlmostEqual(cues[1]["end_seconds"], 1.6)
        self.assertAlmostEqual(cues[2]["start_seconds"], 10.04)
        self.assertAlmostEqual(cues[2]["end_seconds"], 11.24)
        self.assertFalse(any(c["start_seconds"] < 10.04 and c["end_seconds"] > 2.0 for c in cues))
        self.assertIn("سلام بچه‌ها.", srt)
        self.assertIn("امروز با هم شروع می‌کنیم.", srt)

    def test_rejects_caption_chunk_that_overruns_intro(self):
        with self.assertRaisesRegex(ValueError, "exceeds its narration section"):
            build_parisa_srt(
                [{"text": "متن معرفی پریسا", "duration_seconds": 2.1, "gap_after_seconds": 0}],
                [{"text": "متن اصلی", "duration_seconds": 1.0, "gap_after_seconds": 0}],
                intro_duration_seconds=2.0,
                logo_duration_seconds=8.04,
                audio_duration_seconds=12.0,
            )

    def test_rejects_empty_caption_data(self):
        with self.assertRaisesRegex(ValueError, "No Persian caption cues"):
            build_parisa_srt([], [], 2.0, 8.04, 12.0)


if __name__ == "__main__":
    unittest.main()
