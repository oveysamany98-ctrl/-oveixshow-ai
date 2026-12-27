import unittest
from youtube_discovery import parse_video_id, parse_channel_id_or_handle


class YouTubeDiscoveryParsingTests(unittest.TestCase):
    def test_video_id_formats(self):
        self.assertEqual(parse_video_id("dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(parse_video_id("https://youtu.be/dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(parse_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=3"), "dQw4w9WgXcQ")
        self.assertEqual(parse_video_id("https://youtube.com/shorts/dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertIsNone(parse_video_id("https://example.com/dQw4w9WgXcQ"))

    def test_canonical_channel_url(self):
        self.assertEqual(
            parse_channel_id_or_handle("https://www.youtube.com/channel/UC" + "b" * 22),
            ("id", "UC" + "b" * 22),
        )

    def test_channel_handle_and_id(self):
        self.assertEqual(parse_channel_id_or_handle("https://youtube.com/@MrBeast"), ("handle", "MrBeast"))
        self.assertEqual(parse_channel_id_or_handle("@creator_name"), ("handle", "creator_name"))
        self.assertEqual(parse_channel_id_or_handle("UC" + "a" * 22), ("id", "UC" + "a" * 22))
        self.assertEqual(parse_channel_id_or_handle("Some Channel"), ("query", "Some Channel"))


if __name__ == "__main__":
    unittest.main()
