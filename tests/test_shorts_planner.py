import unittest

from shorts_planner import ShortsPlanError, build_daily_shorts_plans


class DailyShortsPlannerTests(unittest.TestCase):
    def setUp(self):
        self.candidates = [
            {"candidate_id": "a", "source_media_id": 101, "start_seconds": 10,
             "end_seconds": 42, "score": 95, "hook": "باور می‌کنی؟"},
            {"candidate_id": "b", "source_media_id": 101, "start_seconds": 80,
             "end_seconds": 118, "score": 90, "hook": "آخرش غافلگیر می‌شی"},
            {"candidate_id": "c", "source_media_id": 102, "start_seconds": 20,
             "end_seconds": 55, "score": 88, "hook": "این اتفاق عجیبه"},
        ]

    def test_returns_exactly_two_ranked_vertical_plans(self):
        plans = build_daily_shorts_plans(self.candidates, [101, 102])
        self.assertEqual(len(plans), 2)
        self.assertEqual([p["candidate_id"] for p in plans], ["a", "b"])
        self.assertTrue(all(p["target_aspect_ratio"] == "9:16" for p in plans))
        self.assertTrue(all(p["segments"][0]["purpose"] == "short_highlight" for p in plans))

    def test_rejects_overlapping_duplicate_moments(self):
        candidates = [
            {"candidate_id": "a", "source_media_id": 101, "start_seconds": 10,
             "end_seconds": 42, "score": 95},
            {"candidate_id": "b", "source_media_id": 101, "start_seconds": 30,
             "end_seconds": 60, "score": 90},
        ]
        with self.assertRaises(ShortsPlanError):
            build_daily_shorts_plans(candidates, [101])

    def test_requires_exactly_two_and_same_day_source_ids(self):
        with self.assertRaises(ShortsPlanError):
            build_daily_shorts_plans(self.candidates[:1], [101])
        with self.assertRaises(ShortsPlanError):
            build_daily_shorts_plans(self.candidates, [101], required_count=1)
        plans = build_daily_shorts_plans(self.candidates, [101])
        self.assertTrue(all(p["source_media_id"] == 101 for p in plans))

    def test_preserves_source_clip_indexes_across_two_daily_long_videos(self):
        plans = build_daily_shorts_plans(self.candidates, [101, 102])
        self.assertEqual(plans[0]["segments"][0]["clip_index"], 0)
        self.assertEqual(plans[1]["segments"][0]["clip_index"], 0)
        cross_video = [
            {"candidate_id": "from-first", "source_media_id": 101,
             "start_seconds": 0, "end_seconds": 30, "score": 80},
            {"candidate_id": "from-second", "source_media_id": 102,
             "start_seconds": 5, "end_seconds": 35, "score": 95},
        ]
        plans = build_daily_shorts_plans(cross_video, [101, 102])
        self.assertEqual([p["candidate_id"] for p in plans],
                         ["from-second", "from-first"])
        self.assertEqual([p["segments"][0]["clip_index"] for p in plans], [1, 0])

    def test_rejects_non_finite_timings_scores_and_boolean_source_ids(self):
        candidates = self.candidates + [
            {"candidate_id": "nan", "source_media_id": 101, "start_seconds": float("nan"), "end_seconds": 40, "score": 100},
            {"candidate_id": "inf", "source_media_id": 101, "start_seconds": 10, "end_seconds": float("inf"), "score": 100},
            {"candidate_id": "bad-score", "source_media_id": 101, "start_seconds": 10, "end_seconds": 40, "score": float("nan")},
            {"candidate_id": "bool-id", "source_media_id": True, "start_seconds": 10, "end_seconds": 40, "score": 100},
        ]
        plans = build_daily_shorts_plans(candidates, [101, 102])
        self.assertEqual([p["candidate_id"] for p in plans], ["a", "b"])


    def test_parse_manual_same_source_telegram_request(self):
        from shorts_planner import parse_manual_shorts_render_command
        media_ids, candidates = parse_manual_shorts_render_command(
            "/shortsrender 101 10 42 80 118"
        )
        self.assertEqual(media_ids, [101])
        self.assertEqual([item["source_media_id"] for item in candidates], [101, 101])
        self.assertEqual([item["start_seconds"] for item in candidates], [10.0, 80.0])

    def test_parse_manual_two_source_telegram_request(self):
        from shorts_planner import parse_manual_shorts_render_command
        media_ids, candidates = parse_manual_shorts_render_command(
            "/shortsrender 101 102 10 42 20 55"
        )
        self.assertEqual(media_ids, [101, 102])
        self.assertEqual([item["source_media_id"] for item in candidates], [101, 102])

    def test_manual_request_rejects_bad_ranges_overlap_and_nonfinite_values(self):
        from shorts_planner import parse_manual_shorts_render_command
        bad = [
            "/shortsrender 101 10 20 80 118",
            "/shortsrender 101 10 42 30 60",
            "/shortsrender 101 10 nan 80 118",
            "/shortsrender 101 0 42 80 118 102",
            "/shortsrender 101 101 10 42 80 118",
        ]
        for command in bad:
            with self.subTest(command=command):
                with self.assertRaises(ShortsPlanError):
                    parse_manual_shorts_render_command(command)

    def test_short_render_keeps_source_audio_and_is_honest_about_captions(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        renderer = (root / "edit_renderer.py").read_text(encoding="utf-8")
        server_source = (root / "server.py").read_text(encoding="utf-8")
        self.assertIn('preserve_audio = purpose in {"brand_intro", "short_highlight"}', renderer)
        self.assertIn('command += ["-map", "0:a:0"', renderer)
        self.assertIn("صدای اصلی حفظ شده است", server_source)
        self.assertIn("این مرحله زیرنویس جداگانه اضافه نمی‌کند", server_source)
        self.assertNotIn("نریشن و زیرنویس هنوز باید به هر خروجی اضافه شوند", server_source)

    def test_ignores_out_of_range_and_unknown_sources(self):
        candidates = self.candidates + [
            {"candidate_id": "too-long", "source_media_id": 101, "start_seconds": 0,
             "end_seconds": 200, "score": 100},
            {"candidate_id": "foreign", "source_media_id": 999, "start_seconds": 0,
             "end_seconds": 30, "score": 100},
        ]
        plans = build_daily_shorts_plans(candidates, [101, 102])
        self.assertEqual([p["candidate_id"] for p in plans], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
