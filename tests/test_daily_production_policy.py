"""Keep the executable daily production limits aligned with the channel policy."""
import unittest

from server import DAILY_LIMITS


class DailyProductionPolicyTests(unittest.TestCase):
    def test_long_form_daily_cap_is_two(self):
        self.assertEqual(DAILY_LIMITS["long_videos"], {"minimum": 2, "maximum": 2})

    def test_exactly_two_shorts_are_required(self):
        self.assertEqual(DAILY_LIMITS["shorts"], {"minimum": 2, "maximum": 2})

    def test_daily_manager_summary_matches_two_shorts_policy(self):
        from pathlib import Path
        workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "daily.yml").read_text(encoding="utf-8")
        self.assertIn('Daily Shorts target: 2 (selected from the same-day long-form videos)', workflow)
        self.assertNotIn('Daily Shorts limit: 1', workflow)

    def test_shorts_must_come_from_same_day_long_form_content(self):
        self.assertEqual(
            DAILY_LIMITS["shorts_source"],
            "Selected highlights from daily long videos",
        )


if __name__ == "__main__":
    unittest.main()
