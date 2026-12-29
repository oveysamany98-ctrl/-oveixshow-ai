import unittest

from parisa_tts_repeatability_report import render_markdown


class RepeatabilityMarkdownTests(unittest.TestCase):
    def test_report_uses_real_newlines_not_literal_backslash_sequences(self):
        rendered = render_markdown(["# Report", "", "| A | B |", "|---|---|", "| 1 | 2 |"])
        self.assertIn("\n", rendered)
        self.assertNotIn("\\n", rendered)
        self.assertTrue(rendered.endswith("\n"))
        self.assertEqual(rendered.splitlines()[0], "# Report")


if __name__ == "__main__":
    unittest.main()
