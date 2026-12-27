import unittest

import server


class TopicIdeaPromptTests(unittest.TestCase):
    def test_prompt_is_honest_about_live_trend_access(self):
        prompt = server.build_topic_ideas_prompt()
        self.assertIn("do NOT have live access", prompt)
        self.assertIn("verified trends", prompt)
        self.assertIn("exactly 8", prompt.lower())

    def test_prompt_includes_channel_context_without_unbounded_input(self):
        context = "کانال فارسی فان"
        prompt = server.build_topic_ideas_prompt(context)
        self.assertIn(context, prompt)
        oversized = "x" * 2000
        bounded = server.build_topic_ideas_prompt(oversized)
        self.assertNotIn("x" * 1001, bounded)
        self.assertIn("x" * 1000, bounded)

    def test_automatic_selection_prompt_returns_one_topic_only(self):
        prompt = server.build_topic_selection_prompt("۱. ایده اول\\n۲. ایده دوم")
        self.assertIn("Return ONLY the selected Persian topic title", prompt)
        self.assertIn("Do not claim live trend verification", prompt)
        self.assertIn("ایده اول", prompt)

    def test_prompt_requires_faceless_safe_production(self):
        prompt = server.build_topic_ideas_prompt()
        self.assertIn("faceless channel", prompt)
        self.assertIn("unsafe hidden-camera setups", prompt)
        self.assertIn("two distinct Shorts", prompt)


if __name__ == "__main__":
    unittest.main()
