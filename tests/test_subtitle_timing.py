import unittest

from subtitle_timing import (
    SubtitleTimingError,
    parse_subtitle_timestamps,
    protected_intervals_from_cues,
)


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

    def test_parses_srt_and_webvtt_timestamp_lines_without_reading_text(self):
        srt = """1
00:00:01,200 --> 00:00:02,500
سلام

2
00:00:03,000 --> 00:00:04,250
متن زیرنویس
"""
        vtt = """WEBVTT

00:01.200 --> 00:02.500 align:start
Hello

00:03.000 --> 00:04.250
World
"""
        expected = [
            {"start_seconds": 1.2, "end_seconds": 2.5},
            {"start_seconds": 3.0, "end_seconds": 4.25},
        ]
        self.assertEqual(parse_subtitle_timestamps(srt, 10), expected)
        self.assertEqual(parse_subtitle_timestamps(vtt, 10), expected)

    def test_parser_rejects_malformed_or_out_of_range_timestamps(self):
        with self.assertRaises(SubtitleTimingError):
            parse_subtitle_timestamps("00:00:03,000 --> broken", 10)
        with self.assertRaises(SubtitleTimingError):
            parse_subtitle_timestamps("00:00:09,000 --> 00:00:11,000", 10)

    def test_rejects_invalid_cue_and_merge_gap(self):
        with self.assertRaises(SubtitleTimingError):
            protected_intervals_from_cues([{"start_seconds": 4, "end_seconds": 2}], 5)
        with self.assertRaises(SubtitleTimingError):
            protected_intervals_from_cues([], 5, merge_gap_seconds=3)


if __name__ == "__main__":
    unittest.main()
