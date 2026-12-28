import unittest

from subtitle_matching import match_subtitle_sidecars


class SubtitleMatchingTests(unittest.TestCase):
    def test_matches_only_exact_case_insensitive_stems(self):
        clips = ["Intro.MP4", "Scene 02.mp4", "Outro.mov"]
        assets = [
            {"id": 31, "file_name": "scene 02.VTT"},
            {"id": 30, "file_name": "intro.srt"},
            {"id": 29, "file_name": "intro.vtt"},
            {"id": 28, "file_name": "scene-02.srt"},
            {"id": 27, "file_name": "notes.txt"},
        ]
        self.assertEqual(match_subtitle_sidecars(clips, assets), [30, 31, None])

    def test_ignores_invalid_ids_and_empty_stems(self):
        self.assertEqual(
            match_subtitle_sidecars(
                ["clip.mp4", ".mp4"],
                [{"id": 0, "file_name": "clip.srt"}, {"id": 9, "file_name": ".vtt"}],
            ),
            [None, None],
        )

    def test_newest_first_exact_match_wins(self):
        self.assertEqual(
            match_subtitle_sidecars(
                ["take.mp4"],
                [{"id": 12, "file_name": "take.srt"}, {"id": 11, "file_name": "take.vtt"}],
            ),
            [12],
        )


if __name__ == "__main__":
    unittest.main()
