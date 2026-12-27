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


if __name__ == "__main__":
    unittest.main()
