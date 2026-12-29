import ast, unittest
from pathlib import Path
SERVER=Path(__file__).resolve().parents[1]/"server.py"
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.source=SERVER.read_text(encoding="utf-8"); cls.tree=ast.parse(cls.source)
  cls.functions={n.name:n for n in cls.tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
 def test_tool_reads_saved_script_and_persists_validated_package(self):
  self.assertIn("generate_seo_package",self.functions)
  src=ast.get_source_segment(self.source,self.functions["generate_seo_package"])
  self.assertIn("FROM scripts WHERE id=%s",src); self.assertIn('purpose="seo_thumbnail"',src)
  self.assertIn("parse_seo_package",src); self.assertIn("INSERT INTO seo_packages",src)
 def test_short_requires_exact_excerpt_and_valid_timecodes(self):
  src=ast.get_source_segment(self.source,self.functions["generate_seo_package"])
  for field in ("short_excerpt","short_start_seconds","short_end_seconds","missing_short_excerpt"): self.assertIn(field,src)
  self.assertIn("duration < 15 or duration > 60",src)
 def test_no_publish_or_thumbnail_generation_claim(self):
  src=ast.get_source_segment(self.source,self.functions["generate_seo_package"])
  self.assertIn("No image was generated and nothing was published.",src)
  self.assertNotIn("youtube_upload",src)
 def test_saved_package_can_be_retrieved(self):
  self.assertIn("get_seo_package",self.functions)
  src=ast.get_source_segment(self.source,self.functions["get_seo_package"])
  self.assertIn("FROM seo_packages WHERE id=%s",src)
 def test_manager_and_seo_docs_match_same_source_short_policy(self):
  manager=(Path(__file__).resolve().parents[1]/"agents"/"manager.md").read_text(encoding="utf-8")
  seo=(Path(__file__).resolve().parents[1]/"agents"/"seo_thumbnail.md").read_text(encoding="utf-8")
  self.assertIn("both may come from one video or from different videos",manager)
  self.assertIn("They may come from the same video or from different videos",seo)
  self.assertNotIn("Each Short must come from a different",manager+seo)
 def test_schema_has_package_history(self):
  self.assertIn("CREATE TABLE IF NOT EXISTS seo_packages",self.source)
  self.assertIn("script_id BIGINT NOT NULL REFERENCES scripts(id)",self.source)
if __name__=="__main__": unittest.main()
class TelegramSeoWorkflowTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.source=SERVER.read_text(encoding="utf-8")
 def test_saved_script_menu_has_owner_action_buttons(self):
  start=self.source.index('if command_name == "/scripts":')
  end=self.source.index('if command_name.startswith("script_storyboard:")',start)
  block=self.source[start:end]
  helper_start=self.source.index("def saved_script_keyboard(")
  helper_end=self.source.index("def telegram_main_keyboard(",helper_start)
  helper=self.source[helper_start:helper_end]
  self.assertIn('callback_data": f"script_seo:{script_id}"',helper)
  self.assertIn('callback_data": f"script_seo_refresh:{script_id}"',helper)
  self.assertIn('callback_data": f"script_shortseo:{script_id}"',helper)
  self.assertIn('callback_data": f"script_storyboard:{script_id}"',helper)
  self.assertIn('callback_data": f"script_visuals:{script_id}"',helper)
  self.assertIn("reply_markup=saved_script_keyboard(saved_scripts)",block)
  self.assertIn("await generate_seo_package(script_id)",block)
  self.assertIn("یک درخواست Gemini مصرف می‌کند",block)
 def test_shortseo_telegram_command_requires_exact_excerpt_and_timecodes(self):
  start=self.source.index('if command_name == "/shortseo":')
  end=self.source.index('if command_name == "/scripts":',start)
  block=self.source[start:end]
  self.assertIn('command_body[1].split("|", 1)',block)
  self.assertIn("short_excerpt=excerpt",block)
  self.assertIn("short_start_seconds=start_seconds",block)
  self.assertIn("short_end_seconds=end_seconds",block)
  self.assertIn("15 <= end_seconds - start_seconds <= 60",block)
  self.assertIn("چیزی منتشر نشده است",block)
 def test_shortseo_button_explains_required_source_excerpt(self):
  start=self.source.index('if command_name.startswith("script_shortseo:"):')
  end=self.source.index('if command_name == "/shortseo":',start)
  block=self.source[start:end]
  self.assertIn("/shortseo {script_id} 35 65 |",block)
  self.assertIn("متن دقیق",block)
 def test_telegram_seo_output_is_review_only(self):
  start=self.source.index('if command_name.startswith(("script_seo:", "script_seo_refresh:")):')
  end=self.source.index('if command_name.startswith("script_storyboard:")',start)
  block=self.source[start:end]
  self.assertIn("thumbnail_prompt",block)
  self.assertIn("تصویر کاور در صورت نیاز با دکمه‌های بعدی ساخته می‌شود",block)
  self.assertIn("چیزی در یوتیوب منتشر نشده",block)
 def test_opening_saved_seo_package_does_not_call_gemini_when_available(self):
  start=self.source.index('if command_name.startswith(("script_seo:", "script_seo_refresh:")):')
  end=self.source.index('if command_name.startswith("script_full:"):',start)
  block=self.source[start:end]
  self.assertIn("FROM seo_packages p",block)
  self.assertIn("ORDER BY p.created_at DESC, p.id DESC",block)
  self.assertIn("if not refresh_seo:",block)
  self.assertIn("if result is None:",block)
 def test_regeneration_is_explicit_and_accounted(self):
  start=self.source.index('if command_name.startswith(("script_seo:", "script_seo_refresh:")):')
  end=self.source.index('if command_name.startswith("script_full:"):',start)
  block=self.source[start:end]
  self.assertIn("script_seo_refresh:",block)
  self.assertIn("درخواست Gemini مصرف می‌کند",block)
  self.assertIn("await generate_seo_package(script_id)",block)
