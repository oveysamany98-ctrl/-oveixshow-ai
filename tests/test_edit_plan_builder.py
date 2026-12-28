import unittest

from edit_plan_builder import (
    BRAND_INTRO_DURATION_SECONDS,
    EditPlanBuildError,
    add_parisa_intro_and_brand_motion,
)


class ParisaBrandedOpeningTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "target_aspect_ratio": "16:9",
            "segments": [
                {"clip_index": 0, "start_seconds": 0, "end_seconds": 4, "purpose": "main_content"},
                {"clip_index": 1, "start_seconds": 2, "end_seconds": 7, "purpose": "main_content"},
                {"clip_index": 2, "start_seconds": 0, "end_seconds": 5, "purpose": "main_content"},
            ],
            "review_required": True,
        }
        self.media_ids = [101, 202, 303]
        self.clips = [
            {"duration_seconds": 12.0},
            {"duration_seconds": 6.75},
            {"duration_seconds": 18.0},
        ]

    def test_inserts_intro_then_exact_logo_and_removes_intro_from_main_content(self):
        result = add_parisa_intro_and_brand_motion(
            self.plan, self.media_ids, self.clips, 202, "parisa_on_screen_intro"
        )
        segments = result["segments"]
        self.assertEqual(segments[0]["purpose"], "parisa_on_screen_intro")
        self.assertEqual(segments[0]["clip_index"], 1)
        self.assertEqual(segments[0]["end_seconds"], 6.75)
        self.assertEqual(segments[1]["purpose"], "brand_intro")
        self.assertEqual(segments[1]["end_seconds"], BRAND_INTRO_DURATION_SECONDS)
        self.assertEqual([item["clip_index"] for item in segments[2:]], [0, 2])
        self.assertTrue(result["contains_parisa_intro"])
        self.assertTrue(result["contains_brand_intro"])
        self.assertEqual(result["parisa_intro_media_id"], 202)
        self.assertEqual(self.plan["segments"][1]["purpose"], "main_content")

    def test_supports_voice_intro_but_never_inserts_logo_without_intro(self):
        result = add_parisa_intro_and_brand_motion(
            self.plan, self.media_ids, self.clips, 101, "parisa_voice_intro"
        )
        self.assertEqual(result["segments"][0]["purpose"], "parisa_voice_intro")
        self.assertEqual(result["segments"][1]["purpose"], "brand_intro")

    def test_rejects_wrong_mode_aspect_ratio_and_unknown_intro(self):
        for plan, media_id, mode in (
            ({**self.plan, "target_aspect_ratio": "9:16"}, 101, "parisa_voice_intro"),
            (self.plan, 999, "parisa_voice_intro"),
            (self.plan, 101, "main_content"),
        ):
            with self.subTest(media_id=media_id, mode=mode):
                with self.assertRaises(EditPlanBuildError):
                    add_parisa_intro_and_brand_motion(
                        plan, self.media_ids, self.clips, media_id, mode
                    )

    def test_rejects_intro_outside_one_to_thirty_seconds(self):
        for duration in (0.5, 30.01, float("inf")):
            clips = [dict(item) for item in self.clips]
            clips[0]["duration_seconds"] = duration
            with self.subTest(duration=duration):
                with self.assertRaises(EditPlanBuildError):
                    add_parisa_intro_and_brand_motion(
                        self.plan, self.media_ids, clips, 101, "parisa_on_screen_intro"
                    )

    def test_appends_on_screen_outro_after_main_content(self):
        result = add_parisa_intro_and_brand_motion(
            self.plan, self.media_ids, self.clips, 101, "parisa_on_screen_intro",
            outro_media_id=303, outro_mode="parisa_on_screen_outro",
        )
        self.assertEqual(result["segments"][-1]["purpose"], "parisa_on_screen_outro")
        self.assertEqual(result["segments"][-1]["clip_index"], 2)
        self.assertEqual([item["clip_index"] for item in result["segments"][2:-1]], [1])
        self.assertTrue(result["contains_parisa_outro"])

    def test_rejects_same_clip_as_intro_and_outro(self):
        with self.assertRaisesRegex(EditPlanBuildError, "different clip"):
            add_parisa_intro_and_brand_motion(
                self.plan, self.media_ids, self.clips, 101, "parisa_on_screen_intro",
                outro_media_id=101, outro_mode="parisa_on_screen_outro",
            )

    def test_rejects_duplicate_brand_opening(self):
        plan = {
            **self.plan,
            "segments": [
                *self.plan["segments"],
                {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
            ],
        }
        with self.assertRaises(EditPlanBuildError):
            add_parisa_intro_and_brand_motion(
                plan, self.media_ids, self.clips, 101, "parisa_voice_intro"
            )


if __name__ == "__main__":
    unittest.main()
