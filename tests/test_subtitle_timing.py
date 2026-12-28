import unittest

from subtitle_timing import SubtitleTimingError, protected_intervals_from_cues


class SubtitleTimingTests(unittest.TestCase):
    def test_merges_adjacent_cues_into_protected_speech_blocks(self):
        result = protected_intervals_from_cues([
            {"start_seconds": 0.4, "end_seconds": 1.8},
            {"start_seconds": 2.0, "end_seconds": 3.1},
            {"start_seconds": 5.0, "end_seconds": 6.0},
        ], 10)
        self.assertEqual(result, [
            {"start_seconds": 0.4, "end_seconds": 3.1},
            {"start_seconds": 5.0, "end_seconds": 6.0},
        ])

    def test_sorts_overlapping_cues(self):
        result = protected_intervals_from_cues([
            {"start_seconds": 2, "end_seconds": 4},
            {"start_seconds": 1, "end_seconds": 3},
        ], 5)
        self.assertEqual(result, [{"start_seconds": 1.0, "end_seconds": 4.0}])

    def test_rejects_invalid_cue_and_merge_gap(self):
        with self.assertRaises(SubtitleTimingError):
            protected_intervals_from_cues([{"start_seconds": 4, "end_seconds": 2}], 5)
        with self.assertRaises(SubtitleTimingError):
            protected_intervals_from_cues([], 5, merge_gap_seconds=3)


if __name__ == "__main__":
    unittest.main()
