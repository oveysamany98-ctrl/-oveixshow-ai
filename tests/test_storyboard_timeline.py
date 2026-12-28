import unittest

from storyboard_timeline import (
    StoryboardTimelineError,
    align_storyboard_clips,
    parse_storyboard_timeline,
)


class StoryboardTimelineTests(unittest.TestCase):
    def test_parses_scene_ids_timecodes_and_sorts_by_storyboard_time(self):
        text = """
[STORYBOARD_BEGIN]
### Scene 02 — 00:00:05.000 → 00:00:10.000
Visual action: a red car drives through the rain.
Narration: The journey begins in the city.
### Scene 01 — 00:00:00.000 → 00:00:05.000
Visual action: a wide establishing shot of the city.
Narration: The city wakes before sunrise.
[STORYBOARD_END]
"""
        result = parse_storyboard_timeline(text)
        self.assertEqual([s["scene_id"] for s in result["scenes"]], ["01", "02"])
        self.assertEqual(result["scenes"][0]["duration_seconds"], 5.0)
        self.assertEqual(result["timeline_end_seconds"], 10.0)
        self.assertEqual(result["warnings"], [])

    def test_parses_persian_scene_headings_and_digits(self):
        result = parse_storyboard_timeline(
            "### صحنه ۱ | ۰۰:۰۰:۰۰ - ۰۰:۰۰:۰۴\nکنش تصویری: نمای باز"
        )
        self.assertEqual(result["scenes"][0]["scene_id"], "1")
        self.assertEqual(result["scenes"][0]["end_seconds"], 4.0)

    def test_reports_timeline_gaps_and_overlaps(self):
        result = parse_storyboard_timeline(
            "Scene 01 | 00:00:00 - 00:00:04\nvisual one\n"
            "Scene 02 | 00:00:05 - 00:00:08\nvisual two\n"
            "Scene 03 | 00:00:07 - 00:00:10\nvisual three"
        )
        self.assertEqual(
            [item["type"] for item in result["warnings"]],
            ["timeline_gap", "timeline_overlap"],
        )

    def test_rejects_missing_timecodes_duplicate_ids_and_empty_text(self):
        invalid = (
            "",
            "Scene 01\nNo explicit timing.",
            "Scene 01 | 00:00:00 - 00:00:04\none\n"
            "Scene 01 | 00:00:04 - 00:00:08\ntwo",
        )
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(StoryboardTimelineError):
                    parse_storyboard_timeline(value)

    def test_flags_possible_redundant_scenes_without_claiming_semantics(self):
        common = (
            "Narration: the ancient castle stands above the river while the "
            "travelers discover a hidden passage beneath the northern tower. "
            "Visual action: camera moves slowly across the ancient stone walls "
            "and reveals the hidden passage beneath the northern tower."
        )
        result = parse_storyboard_timeline(
            "Scene 01 | 00:00:00 - 00:00:05\n" + common
            + "\nScene 02 | 00:00:05 - 00:00:10\n" + common
        )
        self.assertEqual(len(result["duplicate_scene_pairs"]), 1)
        self.assertEqual(result["warnings"][0]["type"], "possible_redundant_scene")

    def test_exact_scene_filename_matches_allow_safe_auto_ordering(self):
        timeline = parse_storyboard_timeline(
            "Scene 01 | 00:00:00 - 00:00:05\nfirst scene\n"
            "Scene 02 | 00:00:05 - 00:00:10\nsecond scene"
        )
        result = align_storyboard_clips(
            timeline,
            [
                {"media_id": 202, "file_name": "scene_02.mp4"},
                {"media_id": 201, "file_name": "scene_01.MP4"},
            ],
        )
        self.assertTrue(result["auto_ordered"])
        self.assertEqual(result["ordered_media_ids"], [201, 202])

    def test_partial_or_ambiguous_matches_never_guess_order(self):
        timeline = parse_storyboard_timeline(
            "Scene 01 | 00:00:00 - 00:00:05\nfirst scene\n"
            "Scene 02 | 00:00:05 - 00:00:10\nsecond scene"
        )
        partial = align_storyboard_clips(
            timeline,
            [
                {"media_id": 201, "file_name": "scene_01.mp4"},
                {"media_id": 202, "file_name": "random_upload.mp4"},
            ],
        )
        self.assertFalse(partial["auto_ordered"])
        self.assertEqual(partial["ordered_media_ids"], [])
        ambiguous = align_storyboard_clips(
            timeline,
            [
                {"media_id": 201, "file_name": "scene_01.mp4"},
                {"media_id": 202, "file_name": "scene_01.mov"},
                {"media_id": 203, "file_name": "scene_02.mp4"},
            ],
        )
        self.assertFalse(ambiguous["auto_ordered"])
        self.assertEqual(ambiguous["ambiguous_scene_ids"], ["01"])


if __name__ == "__main__":
    unittest.main()
