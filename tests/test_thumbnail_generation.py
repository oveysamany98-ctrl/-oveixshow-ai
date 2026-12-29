import ast
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "server.py"


class ThumbnailGenerationWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SERVER.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.functions = {
            node.name: node for node in cls.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }

    def test_owner_triggered_generator_uses_image_model_and_accounting(self):
        self.assertIn("generate_thumbnail_image_for_owner", self.functions)
        source = ast.get_source_segment(
            self.source, self.functions["generate_thumbnail_image_for_owner"]
        )
        self.assertIn('"gemini-3.1-flash-image"', source)
        self.assertIn('"response_format"', source)
        self.assertIn('"image_size": "1K"', source)
        self.assertIn('purpose="thumbnail_image"', source)
        self.assertIn("call_gemini(", source)
        self.assertIn("compose_persian_thumbnail", source)
        self.assertIn("ensure_persian_font_ready", source)
        self.assertLess(source.index("ensure_persian_font_ready"), source.index("call_gemini("))
        self.assertIn("recommended_title", source)
        self.assertIn("ThumbnailCompositionError", source)
        self.assertIn("storage.head_bucket", source)
        self.assertLess(source.index("storage.head_bucket"), source.index("call_gemini("))

    def test_private_storage_is_verified_and_owner_scoped(self):
        source = ast.get_source_segment(
            self.source, self.functions["generate_thumbnail_image_for_owner"]
        )
        self.assertIn('existing["user_id"]', source)
        self.assertIn('existing["chat_id"]', source)
        self.assertIn('existing["title"]', source)
        self.assertIn('winner["title"]', source)
        self.assertIn("storage.put_object", source)
        self.assertIn("storage.head_object", source)
        self.assertIn("storage.delete_object", source)
        self.assertIn("outputs/thumbnails/", source)

    def test_one_saved_image_per_package_and_format_is_reused(self):
        source = ast.get_source_segment(
            self.source, self.functions["generate_thumbnail_image_for_owner"]
        )
        self.assertIn("seo_thumbnail_assets", source)
        self.assertIn("ON CONFLICT (seo_package_id, target) DO NOTHING", source)
        self.assertIn('"reused": True', source)

    def test_telegram_generation_requires_explicit_callback_and_downloads_private_asset(self):
        start = self.source.index('if command_name.startswith("seo_thumb:"):')
        end = self.source.index('if command_name.startswith("script_shortseo:")', start)
        block = self.source[start:end]
        self.assertIn("generate_thumbnail_image_for_owner", block)
        self.assertIn("media_download:", block)
        self.assertIn("محدودیت سهمیه", block)
        self.assertIn("seo_thumb:", self.source)
        self.assertIn("تایپوگرافی فارسی", block)

    def test_schema_tracks_thumbnail_asset_to_media_object(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS seo_thumbnail_assets", self.source)
        self.assertIn("UNIQUE (seo_package_id, target)", self.source)
        self.assertIn("REFERENCES media_objects(id)", self.source)
        self.assertLess(
            self.source.index("CREATE TABLE IF NOT EXISTS media_objects"),
            self.source.index("CREATE TABLE IF NOT EXISTS seo_thumbnail_assets"),
        )
        self.assertLess(
            self.source.index("CREATE TABLE IF NOT EXISTS seo_packages"),
            self.source.index("CREATE TABLE IF NOT EXISTS seo_thumbnail_assets"),
        )

    def test_concurrent_thumbnail_requests_are_locked_and_stale_locks_expire(self):
        source = ast.get_source_segment(
            self.source, self.functions["generate_thumbnail_image_for_owner"]
        )
        self.assertIn("seo_thumbnail_generation_locks", source)
        self.assertIn("ON CONFLICT (seo_package_id, target) DO NOTHING", source)
        self.assertIn("thumbnail_in_progress", source)
        self.assertIn("INTERVAL '15 minutes'", source)
        self.assertIn("release_thumbnail_generation_lock_sync", source)


if __name__ == "__main__":
    unittest.main()
