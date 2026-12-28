import subprocess
import unittest
from unittest.mock import patch

from smart_editing import SmartAnalysisError, analyze_clip


def completed(stderr="", returncode=0):
    return subprocess.CompletedProcess([], returncode, "", stderr)


class SmartEditingAnalysisTests(unittest.TestCase):
    def test_extracts_duration_dimensions_scene_changes_and_silence(self):
        results = [
            completed("Duration: 00:00:20.00, start: 0.0\n Stream #0:0: Video: h264, 1920x1080"),
            completed("[Parsed_showinfo] n:1 pts_time:4.250\n[Parsed_showinfo] n:2 pts_time:9.500"),
            completed("silence_start: 2.000\nsilence_end: 3.000 | silence_duration: 1.000"),
        ]
        with patch("smart_editing.subprocess.run", side_effect=results):
            result = analyze_clip("ffmpeg", "clip.mp4")
        self.assertEqual(result["duration_seconds"], 20.0)
        self.assertEqual((result["width"], result["height"]), (1920, 1080))
        self.assertEqual(result["scene_change_candidates"], [4.25, 9.5])
        self.assertEqual(result["silence_intervals"], [{
            "start_seconds": 2.0, "end_seconds": 3.0, "duration_seconds": 1.0
        }])

    def test_rejects_unreasonable_scene_threshold(self):
        with self.assertRaises(SmartAnalysisError):
            analyze_clip("ffmpeg", "clip.mp4", scene_threshold=0.99)

    def test_rejects_long_source_before_expensive_analysis(self):
        with patch("smart_editing.subprocess.run", return_value=completed(
            "Duration: 01:00:00.00, start: 0.0"
        )) as run:
            with self.assertRaisesRegex(SmartAnalysisError, "duration limit"):
                analyze_clip("ffmpeg", "clip.mp4")
        self.assertEqual(run.call_count, 1)

    def test_scene_analysis_failure_is_reported(self):
        results = [
            completed("Duration: 00:00:10.00, start: 0.0"),
            completed("scene filter error", returncode=1),
        ]
        with patch("smart_editing.subprocess.run", side_effect=results):
            with self.assertRaisesRegex(SmartAnalysisError, "Visual scene analysis failed"):
                analyze_clip("ffmpeg", "clip.mp4")

    def test_audio_analysis_failure_does_not_discard_visual_analysis(self):
        results = [
            completed("Duration: 00:00:10.00, start: 0.0"),
            completed("[Parsed_showinfo] pts_time:2.0"),
            completed("No audio stream", returncode=1),
        ]
        with patch("smart_editing.subprocess.run", side_effect=results):
            result = analyze_clip("ffmpeg", "clip.mp4")
        self.assertEqual(result["scene_change_candidates"], [2.0])
        self.assertFalse(result["signals"]["audio_analysis_available"])
        self.assertEqual(result["silence_intervals"], [])


if __name__ == "__main__":
    unittest.main()
