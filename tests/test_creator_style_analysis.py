import unittest

from youtube_discovery import analyze_creator_style


class CreatorStyleAnalysisTest(unittest.TestCase):
    def test_reports_metadata_signals_without_claiming_content_analysis(self):
        channel = {"title": "Sample creator", "url": "https://youtube.com/@sample"}
        videos = [
            {
                "title": "5 عجیب‌ترین اتفاق دنیا!",
                "duration": "PT12M",
                "views": 1200,
                "likes": 80,
                "published_at": "2026-12-20T10:00:00Z",
            },
            {
                "title": "چرا این اتفاق افتاد؟",
                "duration": "PT8M",
                "views": 800,
                "likes": 40,
                "published_at": "2026-12-15T10:00:00Z",
            },
        ]
        result = analyze_creator_style(channel, videos)
        self.assertEqual(result["sample_size"], 2)
        self.assertEqual(result["format_signals"]["average_duration_minutes"], 10.0)
        self.assertEqual(result["format_signals"]["question_title_share_percent"], 50)
        self.assertIn("No video footage or transcript", result["basis"])
        self.assertTrue(result["originality_rules"])


if __name__ == "__main__":
    unittest.main()
