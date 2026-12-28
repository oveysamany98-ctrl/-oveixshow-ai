import unittest
from pathlib import Path

from parisa_identity_gate import visible_parisa_media_ids


class ParisaIdentityGateTests(unittest.TestCase):
    def test_voice_only_intro_does_not_require_face_identity(self):
        plan = {"segments": [
            {"purpose": "parisa_voice_intro", "clip_index": 0},
            {"purpose": "brand_intro"},
            {"purpose": "main_content", "clip_index": 1},
        ]}
        self.assertEqual(visible_parisa_media_ids([10, 20], plan), [])

    def test_visible_intro_and_outro_are_selected(self):
        plan = {"segments": [
            {"purpose": "parisa_on_screen_intro", "clip_index": 1},
            {"purpose": "brand_intro"},
            {"purpose": "main_content", "clip_index": 0},
            {"purpose": "parisa_on_screen_outro", "clip_index": 2},
        ]}
        self.assertEqual(visible_parisa_media_ids([10, 20, 30], plan), [20, 30])

    def test_visible_body_scenes_are_checked(self):
        plan = {"segments": [
            {"purpose": "main_content", "clip_index": 0},
            {"purpose": "parisa_on_screen", "clip_index": 1},
        ]}
        self.assertEqual(visible_parisa_media_ids([10, 20], plan), [20])

    def test_repeated_visible_clip_is_checked_once(self):
        plan = {"segments": [
            {"purpose": "parisa_on_screen_intro", "clip_index": 0},
            {"purpose": "parisa_on_screen_outro", "clip_index": 0},
        ]}
        self.assertEqual(visible_parisa_media_ids([10], plan), [10])

    def test_invalid_visible_clip_index_fails_closed(self):
        with self.assertRaises(ValueError):
            visible_parisa_media_ids([10], {"segments": [
                {"purpose": "parisa_on_screen_intro", "clip_index": 2}
            ]})

    def test_missing_segments_fails_closed(self):
        with self.assertRaises(ValueError):
            visible_parisa_media_ids([10], {})

    def test_render_worker_runs_fail_closed_gate_before_visible_parisa_render(self):
        server = (Path(__file__).resolve().parents[1] / "server.py").read_text(encoding="utf-8")
        render_branch = server[server.index('elif task_type == "render_edit":'):]
        self.assertLess(
            render_branch.index("validate_parisa_identity_for_edit"),
            render_branch.index("render_edit_video_from_media"),
        )
        self.assertIn("parisa_reference_not_registered", server)
        self.assertIn("parisa_identity_qc_blocked", server)
        self.assertIn("parisa_identity_provider", server)
        self.assertIn('clip_parisa_visible:', server)
        self.assertIn('parisa_visible_media_ids=[', server)
        renderer = (Path(__file__).resolve().parents[1] / "edit_renderer.py").read_text(encoding="utf-8")
        self.assertIn('"parisa_on_screen"', renderer)


if __name__ == "__main__":
    unittest.main()
