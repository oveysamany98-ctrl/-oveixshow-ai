import ast
import unittest
from pathlib import Path


SERVER_PATH = Path(__file__).resolve().parents[1] / "server.py"


def function_string_constants(tree, function_name):
    node = next(
        item for item in tree.body
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        and item.name == function_name
    )
    return {
        item.value
        for item in ast.walk(node)
        if isinstance(item, ast.Constant) and isinstance(item.value, str)
    }


class TelegramInlineNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(SERVER_PATH.read_text(encoding="utf-8"))

    def test_video_results_have_inline_navigation(self):
        values = function_string_constants(self.tree, "youtube_video_keyboard")
        self.assertTrue({"yt_trends", "yt_search", "yt_sources", "menu_home"} <= values)

    def test_channel_results_have_saved_sources_and_home(self):
        values = function_string_constants(self.tree, "youtube_channel_keyboard")
        self.assertTrue({"yt_sources", "menu_home"} <= values)

    def test_main_menu_exposes_content_categories_and_daily_report(self):
        values = function_string_constants(self.tree, "telegram_main_keyboard")
        self.assertIn("yt_categories", values)
        self.assertIn("menu_report", values)
        source = SERVER_PATH.read_text(encoding="utf-8")
        self.assertIn('"menu_report": ("گزارش روزانه 📅", None)', source)
        self.assertIn('"menu_report": "/report"', source)
        self.assertIn('if command_name == "/report" or', source)


    def test_category_search_supports_multiple_content_formats(self):
        source = SERVER_PATH.read_text(encoding="utf-8")
        for category in (
            "funny", "educational", "unsolved", "scary", "mystery",
            "real_events", "science", "challenge", "stories",
            "documentary", "gaming",
        ):
            self.assertIn(f'"{category}"', source)
        self.assertIn('command_name.startswith("ytcat:")', source)

    def test_script_creation_offers_storyboard_and_visual_prompts(self):
        source = SERVER_PATH.read_text(encoding="utf-8")
        self.assertIn('callback_data": f"script_storyboard:{script_id}"', source)
        self.assertIn('callback_data": f"script_visuals:{script_id}"', source)
        self.assertIn('command_name.startswith("script_visuals:")', source)
        self.assertIn('if command_name == "/visuals":', source)
        self.assertIn('"[VISUAL_BRIEFS_BEGIN]", "[VISUAL_BRIEFS_END]"', source)

    def test_visual_prompts_are_sent_as_separate_copyable_messages(self):
        source = SERVER_PATH.read_text(encoding="utf-8")
        self.assertIn("def extract_copy_ready_video_prompts(", source)
        self.assertIn("def telegram_send_copyable_prompts(", source)
        self.assertIn(r"[[COPY_PROMPT_BEGIN]]", source)
        self.assertIn(r"[[COPY_PROMPT_END]]", source)
        self.assertIn("await telegram_send_copyable_prompts(", source)
        self.assertIn("220–350 words", source)
        self.assertIn("3,200 characters", source)

    def test_selected_youtube_reference_guides_original_script_generation(self):
        source = SERVER_PATH.read_text(encoding="utf-8")
        self.assertIn("def get_latest_youtube_inspiration_sync(", source)
        self.assertIn("async def researcher(topic: str, inspiration_context: str = \"\")", source)
        self.assertIn("OPTIONAL SELECTED YOUTUBE INSPIRATION", source)
        self.assertIn("Never copy its script, narration, footage", source)
        self.assertIn("get_latest_youtube_inspiration_sync, user_id, chat_id", source)
        self.assertIn("await researcher(parts[1].strip(), inspiration_context)", source)


if __name__ == "__main__":
    unittest.main()
