import ast
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "server.py"

from audio_validation import (
    narration_has_required_opening_silence,
    required_opening_silence_seconds,
)


class OpeningNarrationSilenceTests(unittest.TestCase):
    def test_required_silence_is_intro_plus_logo_duration(self):
        plan = {
            "segments": [
                {"purpose": "parisa_on_screen_intro", "start_seconds": 0, "end_seconds": 6.75},
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
                {"purpose": "main_content", "clip_index": 1, "start_seconds": 0, "end_seconds": 5},
            ]
        }
        self.assertEqual(required_opening_silence_seconds(plan), 14.79)

    def test_no_parisa_intro_requires_no_silence(self):
        self.assertEqual(required_opening_silence_seconds({
            "segments": [{"purpose": "main_content", "clip_index": 0, "start_seconds": 0, "end_seconds": 4}]
        }), 0.0)

    def test_rejects_intro_without_immediately_following_brand_motion(self):
        with self.assertRaisesRegex(ValueError, "followed"):
            required_opening_silence_seconds({
                "segments": [{"purpose": "parisa_voice_intro", "clip_index": 0, "start_seconds": 0, "end_seconds": 4}]
            })

    def test_accepts_silence_starting_at_zero_and_covering_the_opening(self):
        stderr = (
            "[silencedetect] silence_start: 0\n"
            "[silencedetect] silence_end: 14.90 | silence_duration: 14.90\n"
        )
        self.assertTrue(narration_has_required_opening_silence(stderr, 14.79))

    def test_rejects_missing_or_late_or_short_opening_silence(self):
        for stderr in (
            "",
            "silence_start: 0.3\nsilence_end: 15.0",
            "silence_start: 0\nsilence_end: 12.0",
        ):
            with self.subTest(stderr=stderr):
                self.assertFalse(narration_has_required_opening_silence(stderr, 14.79))

    def test_edl_render_persists_requirement_and_manual_mux_cannot_bypass_it(self):
        source = SERVER.read_text(encoding="utf-8")
        tree = ast.parse(source)
        functions = {
            node.name: node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        render = ast.get_source_segment(source, functions["render_edit_video_from_media"])
        mux = ast.get_source_segment(source, functions["mux_narration_and_subtitles"])
        self.assertIn("INSERT INTO media_audio_requirements", render)
        self.assertIn("required_opening_silence_seconds", render)
        self.assertIn("FROM media_audio_requirements WHERE media_object_id=%s", mux)
        self.assertIn("max(float(required_silence_seconds or 0), stored_silence)", mux)

    def test_rejects_invalid_required_silence_duration(self):
        for value in (-1, 61, float("nan")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    narration_has_required_opening_silence("", value)


    def test_presenter_audio_silence_intervals_cover_intro_logo_and_outro(self):
        from audio_validation import required_narration_silence_intervals
        plan = {"segments": [
            {"purpose": "parisa_on_screen_intro", "start_seconds": 0, "end_seconds": 4},
            {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
            {"purpose": "main_content", "start_seconds": 0, "end_seconds": 30},
            {"purpose": "parisa_on_screen_outro", "start_seconds": 0, "end_seconds": 5},
        ]}
        self.assertEqual(required_narration_silence_intervals(plan), [
            {"start_seconds": 0.0, "end_seconds": 12.04},
            {"start_seconds": 42.04, "end_seconds": 47.04},
        ])

    def test_silence_checker_accepts_opening_and_eof_outro(self):
        from audio_validation import narration_has_required_silence_intervals
        diagnostic = "silence_start: 0.000\\nsilence_end: 12.100\\nsilence_start: 42.000"
        self.assertTrue(narration_has_required_silence_intervals(
            diagnostic,
            [{"start_seconds": 0, "end_seconds": 12.04},
             {"start_seconds": 42.04, "end_seconds": 47}],
            47,
        ))

if __name__ == "__main__":
    unittest.main()
