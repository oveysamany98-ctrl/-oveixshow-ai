import ast
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "server.py"


class OwnerScopedMediaToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = SERVER.read_text(encoding="utf-8")
        cls.tree = ast.parse(source)
        cls.functions = {
            node.name: node for node in cls.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        cls.source = source

    def function_source(self, name):
        return ast.get_source_segment(self.source, self.functions[name])

    def test_media_listing_only_returns_configured_owner_files(self):
        source = self.function_source("list_incoming_media")
        self.assertIn("FROM telegram_owner WHERE singleton=TRUE", source)
        self.assertIn("WHERE user_id=%s AND chat_id=%s", source)

    def test_rough_cut_assembly_checks_configured_owner_not_just_matching_owner(self):
        source = self.function_source("assemble_video_from_media")
        self.assertIn("configured_owner", source)
        self.assertIn("All source clips must belong to the configured Telegram owner", source)

    def test_production_job_listing_is_owner_scoped(self):
        source = self.function_source("list_production_jobs")
        self.assertIn("m.user_id=%s AND m.chat_id=%s", source)
        self.assertIn("FROM telegram_owner WHERE singleton=TRUE", source)

    def test_production_job_updates_are_owner_scoped_and_row_locked(self):
        source = self.function_source("update_production_job")
        self.assertIn("m.user_id=%s AND m.chat_id=%s", source)
        self.assertIn("FOR UPDATE OF j", source)
        self.assertIn("configured Telegram owner", source)


if __name__ == "__main__":
    unittest.main()
