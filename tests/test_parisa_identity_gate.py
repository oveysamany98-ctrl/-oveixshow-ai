import unittest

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


if __name__ == "__main__":
    unittest.main()
