import ast
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "server.py"


class TelegramMediaDownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SERVER.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.functions = {
            node.name: node for node in cls.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }

    def test_download_callback_is_owner_and_chat_scoped(self):
        self.assertIn('if command_name.startswith("media_download:"):', self.source)
        self.assertIn("WHERE id=%s AND user_id=%s AND chat_id=%s", self.source)
        self.assertIn('ExpiresIn=900', self.source)

    def test_media_library_has_inline_download_buttons(self):
        self.assertIn('"callback_data": f"media_download:{row[\'id\']}"', self.source)
        self.assertIn('"text": f"⬇️ دریافت فایل #{row[\'id\']}"', self.source)

    def test_completed_worker_jobs_offer_download_buttons(self):
        process = ast.get_source_segment(self.source, self.functions["process_media_task"])
        self.assertIn("output_media_ids", process)
        self.assertIn("partial_output_media_ids", process)
        self.assertIn("intermediate_output_media_id", process)
        self.assertIn("media_download:", process)
        self.assertIn("notify_media_task(task[\"chat_id\"], message, reply_markup=download_markup)", process)

    def test_failed_narration_mux_offers_intermediate_recovery_download(self):
        process = ast.get_source_segment(self.source, self.functions["process_media_task"])
        self.assertIn('result.get("intermediate_output_media_id")', process)
        self.assertIn("recovery_markup", process)
        self.assertIn('media_download:{int(recovery_id)}', process)
        self.assertIn("ترکیب نریشن/زیرنویس ناموفق بود", process)

    def test_persisted_intermediate_output_is_not_retried_after_mux_failure(self):
        process = ast.get_source_segment(self.source, self.functions["process_media_task"])
        recovery_branch = process.index('result.get("intermediate_output_media_id")')
        retry_branch = process.index('elif int(task["attempts"]) < int(task["max_attempts"]):', recovery_branch)
        self.assertLess(recovery_branch, retry_branch)
        self.assertIn('finish_media_task_sync, task_id, "failed", result, error', process[recovery_branch:retry_branch])
        self.assertIn('media_download:{recovery_id}', process[recovery_branch:retry_branch])
        self.assertIn("Retrying the entire task would create another intermediate file", self.source)

    def test_unexpected_post_render_exception_preserves_downloadable_output(self):
        process = ast.get_source_segment(self.source, self.functions["process_media_task"])
        exception_branch = process[process.rfind("    except Exception as exc:"):]
        self.assertIn('locals().get("result")', exception_branch)
        self.assertIn('recovery_result.get("output_media_id")', exception_branch)
        self.assertIn('finish_media_task_sync, task_id, "failed"', exception_branch)
        self.assertIn('media_download:{int(recovery_id)}', exception_branch)
        self.assertIn("Never rerender that persisted file", exception_branch)

    def test_notification_helper_accepts_inline_markup(self):
        source = ast.get_source_segment(self.source, self.functions["notify_media_task"])
        self.assertIn("reply_markup=None", source)
        self.assertIn("telegram_send(chat_id, message, reply_markup=reply_markup)", source)


if __name__ == "__main__":
    unittest.main()
