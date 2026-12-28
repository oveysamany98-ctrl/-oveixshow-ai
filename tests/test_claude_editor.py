import asyncio
import os
import unittest
from unittest.mock import patch

from claude_editor import (
    ClaudeEditorError,
    EDIT_PLAN_SCHEMA,
    create_edit_plan,
    validate_edit_plan,
)


class ClaudeEditorPlanTests(unittest.TestCase):
    def setUp(self):
        self.clips = [{"duration_seconds": 12.5, "file_name": "clip.mp4"}]

    def test_valid_plan_is_normalized_and_clamped(self):
        plan = {
            "version": "1.0",
            "title": "Test",
            "summary": "A short edit",
            "target_aspect_ratio": "9:16",
            "segments": [{
                "clip_index": 0,
                "start_seconds": 1,
                "end_seconds": 12.52,
                "purpose": "hook",
                "on_screen_text": "سلام",
                "notes": "Keep the reaction",
            }],
        }
        result = validate_edit_plan(plan, self.clips)
        self.assertEqual(result["segments"][0]["end_seconds"], 12.5)
        self.assertEqual(result["target_aspect_ratio"], "9:16")

    def test_rejects_unknown_clip_index(self):
        plan = {
            "version": "1.0", "title": "x", "summary": "x",
            "target_aspect_ratio": "16:9",
            "segments": [{
                "clip_index": 1, "start_seconds": 0, "end_seconds": 1,
                "purpose": "hook", "on_screen_text": "", "notes": "",
            }],
        }
        with self.assertRaises(ClaudeEditorError):
            validate_edit_plan(plan, self.clips)

    def test_rejects_cut_outside_source_duration(self):
        plan = {
            "version": "1.0", "title": "x", "summary": "x",
            "target_aspect_ratio": "16:9",
            "segments": [{
                "clip_index": 0, "start_seconds": 0, "end_seconds": 20,
                "purpose": "hook", "on_screen_text": "", "notes": "",
            }],
        }
        with self.assertRaises(ClaudeEditorError):
            validate_edit_plan(plan, self.clips)


    def test_accepts_exact_8_04_second_brand_intro(self):
        clips = [{"duration_seconds": 8.04, "file_name": "oveixshow_logo_motion.mp4"}]
        plan = {
            "version": "1.0", "title": "Oveixshow", "summary": "Brand opener",
            "target_aspect_ratio": "16:9",
            "segments": [{
                "clip_index": 0, "start_seconds": 0, "end_seconds": 8.04,
                "purpose": "brand_intro", "on_screen_text": "", "notes": "Approved logo motion",
            }],
        }
        result = validate_edit_plan(plan, clips)
        self.assertEqual(result["segments"][0]["purpose"], "brand_intro")

    def test_rejects_brand_intro_that_is_not_8_04_seconds(self):
        clips = [{"duration_seconds": 12.0, "file_name": "logo.mp4"}]
        plan = {
            "version": "1.0", "title": "Oveixshow", "summary": "Brand opener",
            "target_aspect_ratio": "16:9",
            "segments": [{
                "clip_index": 0, "start_seconds": 0, "end_seconds": 8.5,
                "purpose": "brand_intro", "on_screen_text": "", "notes": "Wrong duration",
            }],
        }
        with self.assertRaisesRegex(ClaudeEditorError, "exactly 8.04 seconds"):
            validate_edit_plan(plan, clips)

    def test_missing_credentials_fail_before_network_request(self):
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "", "ANTHROPIC_MODEL": ""}, clear=False):
            with self.assertRaisesRegex(ClaudeEditorError, "ANTHROPIC_API_KEY"):
                asyncio.run(create_edit_plan(self.clips, ""))

    def test_provider_schema_avoids_unsupported_numeric_constraints(self):
        serialized = str(EDIT_PLAN_SCHEMA)
        self.assertNotIn("minimum", serialized)
        self.assertNotIn("maximum", serialized)


if __name__ == "__main__":
    unittest.main()
