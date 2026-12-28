import unittest

from editorial_planner import EditorialPlanningError, suggest_editorial_cuts


class EditorialPlannerTests(unittest.TestCase):
    def analysis(self, duration=20, scenes=None, silence=None):
        return {
            "duration_seconds": duration,
            "scene_change_candidates": scenes or [],
            "silence_intervals": silence or [],
        }

    def test_balanced_pacing_prefers_scene_change_near_target_duration(self):
        result = suggest_editorial_cuts(
            self.analysis(scenes=[4.8, 9.9, 15.0]), pace="balanced"
        )
        self.assertEqual(result["segments"][0]["end_seconds"], 4.8)
        self.assertEqual(result["segments"][1]["end_seconds"], 9.9)
        self.assertEqual(result["pace"], "balanced")

    def test_energetic_pacing_uses_shorter_shots(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=12, scenes=[2.5, 5.2, 8.0, 10.5]),
            pace="energetic",
        )
        self.assertGreaterEqual(len(result["segments"]), 3)
        self.assertLessEqual(result["segments"][0]["duration_seconds"], 4.5)

    def test_calm_pacing_uses_longer_target(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=25, scenes=[7.8, 16.0]), pace="calm"
        )
        self.assertEqual(result["segments"][0]["end_seconds"], 7.8)

    def test_silence_edges_are_available_as_boundaries(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=16, silence=[{
                "start_seconds": 4.9, "end_seconds": 5.5
            }])
        )
        self.assertEqual(result["segments"][0]["end_seconds"], 4.9)
        self.assertEqual(result["segments"][0]["outgoing_cut_reason"], "silence_start")

    def test_bpm_alignment_is_reported_and_applied_only_near_beat(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=12, scenes=[4.02, 8.1]),
            music_bpm=120,
        )
        self.assertEqual(result["beat_alignment"], "advisory")
        self.assertTrue(any("near_beat" in s["outgoing_cut_reason"] for s in result["segments"]))

    def test_rejects_invalid_pace_bpm_and_segment_limit(self):
        for kwargs in (
            {"pace": "wild"},
            {"music_bpm": 20},
            {"max_segments": 0},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(EditorialPlanningError):
                    suggest_editorial_cuts(self.analysis(), **kwargs)

    def test_no_candidate_boundaries_uses_explainable_fallback(self):
        result = suggest_editorial_cuts(self.analysis(duration=17))
        self.assertEqual(result["segments"][0]["outgoing_cut_reason"], "pacing_fallback_no_boundary")
        self.assertGreaterEqual(result["segments"][-1]["end_seconds"], 17)


    def test_pacing_assigns_restrained_camera_motion_by_profile(self):
        analysis = self.analysis(duration=20, scenes=[4.8, 9.9, 15.0])
        balanced = suggest_editorial_cuts(analysis, pace="balanced")
        energetic = suggest_editorial_cuts(analysis, pace="energetic")
        calm = suggest_editorial_cuts(analysis, pace="calm")
        self.assertTrue(any(s["camera_motion"] == "slow_push_in" for s in balanced["segments"]))
        self.assertTrue(any(s["camera_motion"] == "slow_push_in" for s in energetic["segments"]))
        self.assertTrue(all(s["camera_motion"] == "none" for s in calm["segments"]))


    def test_protected_dialogue_interval_is_not_split(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=18, scenes=[4.8, 7.0, 10.0, 15.0]),
            protected_intervals=[{"start_seconds": 4.0, "end_seconds": 8.0}],
        )
        boundaries = [segment["end_seconds"] for segment in result["segments"][:-1]]
        self.assertFalse(any(4.03 < point < 7.97 for point in boundaries))

    def test_protected_interval_edges_can_be_used_as_cut_points(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=18, scenes=[]),
            protected_intervals=[{"start_seconds": 4.0, "end_seconds": 8.0}],
        )
        boundaries = [segment["end_seconds"] for segment in result["segments"][:-1]]
        self.assertIn(8.0, boundaries)

    def test_beat_alignment_never_moves_cuts_inside_protected_speech(self):
        result = suggest_editorial_cuts(
            self.analysis(duration=18, scenes=[5.0, 7.5, 10.0, 15.0]),
            music_bpm=120,
            protected_intervals=[{"start_seconds": 4.38, "end_seconds": 8.12}],
        )
        boundaries = [segment["end_seconds"] for segment in result["segments"][:-1]]
        self.assertFalse(any(4.41 < point < 8.09 for point in boundaries))
        self.assertTrue(any(abs(point - 4.38) < 0.001 or abs(point - 8.12) < 0.001 for point in boundaries))

    def test_rejects_invalid_protected_intervals(self):
        for intervals in (
            [{"start_seconds": 5, "end_seconds": 4}],
            [{"start_seconds": -1, "end_seconds": 2}],
            [{"start_seconds": 1}],
        ):
            with self.subTest(intervals=intervals):
                with self.assertRaises(EditorialPlanningError):
                    suggest_editorial_cuts(
                        self.analysis(duration=10), protected_intervals=intervals
                    )


if __name__ == "__main__":
    unittest.main()
