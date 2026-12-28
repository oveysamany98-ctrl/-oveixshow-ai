import ast
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "server.py"


class TelegramClipCollectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SERVER.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_collection_tables_and_upload_token_linkage_exist(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS telegram_clip_collections", self.source)
        self.assertIn("CREATE TABLE IF NOT EXISTS telegram_clip_collection_items", self.source)
        self.assertIn("ADD COLUMN IF NOT EXISTS collection_id BIGINT", self.source)

    def test_upload_tokens_capture_active_collection(self):
        self.assertIn("WHERE user_id=%s AND chat_id=%s AND status='active'", self.source)
        self.assertIn("collection_id, expires_at", self.source)
        self.assertIn("owner.get(\"collection_id\")", self.source)

    def test_inline_clip_workflow_is_present(self):
        for callback in (
            "clip_start", "clip_add", "clip_show", "clip_finish",
            "clip_up:", "clip_down:", "clip_remove:",
        ):
            self.assertIn(callback, self.source)

    def test_main_menu_exposes_clip_collections(self):
        self.assertIn("🎞 مجموعه کلیپ‌ها", self.source)
        self.assertIn('"callback_data": "clip_start"', self.source)

    def test_collection_can_designate_dedicated_parisa_outro_clip(self):
        self.assertIn("parisa_outro_media_id BIGINT", self.source)
        self.assertIn("parisa_outro_mode TEXT", self.source)
        self.assertIn('"callback_data": f"clip_outro_screen:{item[\'id\']}"', self.source)
        self.assertIn('if command_name.startswith("clip_outro_screen:"):', self.source)
        self.assertIn('"purpose": "parisa_on_screen_outro"', (SERVER.parent / "edit_plan_builder.py").read_text(encoding="utf-8"))

    def test_collection_can_designate_dedicated_parisa_intro_clip(self):
        self.assertIn("parisa_intro_media_id BIGINT", self.source)
        self.assertIn("parisa_intro_mode TEXT", self.source)
        self.assertIn('"callback_data": f"clip_intro_screen:{item[\'id\']}"', self.source)
        self.assertIn('"callback_data": f"clip_intro_voice:{item[\'id\']}"', self.source)
        self.assertIn('if command_name.startswith(("clip_intro_screen:", "clip_intro_voice:")):', self.source)
        builder = (SERVER.parent / "edit_plan_builder.py").read_text(encoding="utf-8")
        self.assertIn('"purpose": "brand_intro"', builder)
        self.assertIn("BRAND_INTRO_DURATION_SECONDS = 8.04", builder)

    def test_brand_motion_can_be_registered_from_private_media_library(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS brand_assets", self.source)
        self.assertIn("def register_brand_logo_motion", self.source)
        self.assertIn('if command_name.startswith("brand_logo_set:"):', self.source)
        self.assertIn('"callback_data": f"brand_logo_set:{row[\'id\']}"', self.source)
        self.assertIn("BRAND_INTRO_DURATION_SECONDS", (SERVER.parent / "edit_plan_builder.py").read_text(encoding="utf-8"))

    def test_smart_edit_draft_is_persisted_and_requires_parisa_before_render(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS telegram_edit_drafts", self.source)
        self.assertIn('if command_name.startswith("clip_draft_render:"):', self.source)
        self.assertIn("queue_edit_render", self.source)
        self.assertIn("brand_asset_not_configured", self.source)
        self.assertIn("معرفی تصویری یا صدای معرفی پریسا", self.source)

    def test_smart_edit_render_rejects_stale_collection_drafts(self):
        self.assertIn("current_media_ids", self.source)
        self.assertIn("parisa_intro_media_id", self.source)
        self.assertIn("parisa_outro_media_id", self.source)
        self.assertIn("current_parisa_visible_media_ids", self.source)
        self.assertIn('plan.get("parisa_visible_media_ids")', self.source)
        self.assertIn("کلیپ‌ها، معرفی یا پایان تصویری پریسا تغییر کرده‌اند", self.source)

    def test_smart_edit_render_submission_is_idempotent(self):
        self.assertIn("AND status='draft'", self.source)
        self.assertIn("RETURNING id", self.source)
        self.assertIn("claimed_draft", self.source)
        self.assertIn("هم‌زمان توسط درخواست دیگری", self.source)

    def test_ready_collection_exposes_smart_edit_analysis_and_pace_selection(self):
        self.assertIn('"callback_data": "clip_pace_menu"', self.source)
        self.assertIn('if command_name == "clip_pace_menu":', self.source)
        self.assertIn('"callback_data": "clip_analyze:calm"', self.source)
        self.assertIn('"callback_data": "clip_analyze:balanced"', self.source)
        self.assertIn('"callback_data": "clip_analyze:energetic"', self.source)
        self.assertIn('"clip_analyze", "clip_analyze:calm"', self.source)
        self.assertIn('selected_pace = command_name.split(":", 1)[1]', self.source)
        self.assertIn("pace=selected_pace", self.source)
        self.assertIn("analyze_edit_sources", self.source)
        self.assertIn('target_aspect_ratio="16:9"', self.source)
        self.assertIn("review_required", self.source)
        self.assertIn("معرفی پریسا", self.source)

    def test_smart_edit_auto_matches_owner_subtitle_sidecars(self):
        self.assertIn("from subtitle_matching import match_subtitle_sidecars", self.source)
        self.assertIn("ORDER BY created_at DESC LIMIT 100", self.source)
        self.assertIn("subtitle_media_ids_by_clip", self.source)
        self.assertIn("subtitle_matches", self.source)
        self.assertIn("subtitle_sidecars_used", self.source)
        self.assertIn("file_size BETWEEN 1 AND 200000", self.source)

    def test_smart_analysis_rejects_duplicate_source_media_ids(self):
        analyze = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "analyze_edit_sources"
        )
        source = ast.get_source_segment(self.source, analyze)
        self.assertIn("len(set(ids)) != len(ids)", source)
        self.assertIn('"duplicate_media_ids"', source)

    def test_saved_storyboard_can_be_selected_and_passed_to_smart_analysis(self):
        self.assertIn("ADD COLUMN IF NOT EXISTS storyboard_script_id", self.source)
        self.assertIn('if command_name == "clip_storyboard_menu":', self.source)
        self.assertIn('if command_name.startswith("clip_storyboard_set:"):', self.source)
        self.assertIn('if command_name == "clip_storyboard_clear":', self.source)
        self.assertIn('"callback_data": "clip_storyboard_menu"', self.source)
        self.assertIn("storyboard_text=storyboard_text_for_analysis", self.source)
        self.assertIn("storyboard_excluded_media_ids", self.source)
        self.assertIn('collection.get("parisa_outro_media_id")', self.source)
        self.assertIn('analysis_result.get("source_media_ids")', self.source)

    def test_storyboard_scripts_are_owner_scoped_at_listing_selection_and_analysis(self):
        self.assertIn("ALTER TABLE script_runs ADD COLUMN IF NOT EXISTS user_id BIGINT", self.source)
        self.assertIn("ALTER TABLE script_runs ADD COLUMN IF NOT EXISTS chat_id BIGINT", self.source)
        self.assertIn("JOIN script_runs sr", self.source)
        self.assertIn("JOIN telegram_owner owner ON owner.singleton=TRUE", self.source)
        self.assertIn("sr.user_id=owner.user_id AND sr.chat_id=owner.chat_id", self.source)
        self.assertIn("SELECT s.id, s.topic FROM scripts s", self.source)
        self.assertIn("WHERE s.id=%s AND sr.user_id=owner.user_id AND sr.chat_id=owner.chat_id", self.source)

    def test_ready_collection_can_queue_owner_scoped_rough_cut_once(self):
        self.assertIn("rough_cut_task_id BIGINT", self.source)
        self.assertIn('if command_name == "clip_rough_cut":', self.source)
        self.assertIn("VALUES ('assemble', %s::jsonb, %s, %s)", self.source)
        self.assertIn("m.user_id=%s AND m.chat_id=%s", self.source)
        self.assertIn('"callback_data": "clip_rough_cut"', self.source)


if __name__ == "__main__":
    unittest.main()
