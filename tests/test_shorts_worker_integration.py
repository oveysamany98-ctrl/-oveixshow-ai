import ast
import unittest
from pathlib import Path


SERVER_PATH = Path(__file__).resolve().parents[1] / "server.py"


class ShortsWorkerIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SERVER_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_daily_shorts_queue_tool_is_exposed(self):
        functions = {
            node.name: node for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.assertIn("queue_daily_shorts_render", functions)
        source = ast.get_source_segment(self.source, functions["queue_daily_shorts_render"])
        self.assertIn("telegram_owner", source)
        self.assertIn("owner_or_media_mismatch", source)
        self.assertIn('"render_shorts"', source)
        self.assertIn("Europe/Istanbul", source)
        self.assertIn("created_at >=", source)
        self.assertIn("isinstance(value, bool)", source)

    def test_storyboard_candidate_tool_uses_only_supplied_timecodes(self):
        functions = {
            node.name: node for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.assertIn("suggest_daily_shorts_candidates", functions)
        source = ast.get_source_segment(
            self.source, functions["suggest_daily_shorts_candidates"]
        )
        self.assertIn("Europe/Istanbul", source)
        self.assertIn("shorts_candidate_selection", source)
        self.assertIn("retry_503=False", source)
        self.assertIn("automatic_visual_analysis", source)
        self.assertIn("build_daily_shorts_plans", source)
        self.assertIn("timeline_text", source)

    def test_worker_dispatches_shorts_sequentially(self):
        functions = {
            node.name: node for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        process = functions["process_media_task"]
        source = ast.get_source_segment(self.source, process)
        self.assertIn('task_type == "render_shorts"', source)
        self.assertIn("for plan in plans:", source)
        self.assertIn("render_edit_video_from_media", source)
        self.assertIn('"target_aspect_ratio": "9:16"', source)
        self.assertIn('"partial_output_media_ids"', source)
        self.assertIn("except Exception as exc:", source)


    def test_partial_shorts_are_terminal_and_delivered_without_full_batch_retry(self):
        functions = {
            node.name: node for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        process = ast.get_source_segment(self.source, functions["process_media_task"])
        self.assertIn("if partial_ids:", process)
        self.assertIn('finish_media_task_sync, task_id, "failed", result, error', process)
        self.assertIn("partial_markup", process)
        self.assertIn('callback_data": f"media_download:{int(media_id)}"', process)
        self.assertIn("instead of retrying the whole batch", process)

    def test_database_constraint_and_enqueue_allowlist_include_shorts(self):
        self.assertIn("'render_shorts'", self.source)
        self.assertIn('"render_shorts"', self.source)
        self.assertIn("1 if task_type == \"render_shorts\" else 2", self.source)


if __name__ == "__main__":
    unittest.main()
