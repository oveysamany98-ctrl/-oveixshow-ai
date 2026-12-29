import unittest
from datetime import date
from unittest.mock import patch

import server


class _ReportCursor:
    def __init__(self):
        self.row = None
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        if "FROM script_runs" in query:
            self.row = {"active": 1, "failed": 0}
        elif "FROM scripts" in query:
            self.row = {"total": 3}
        elif "FROM production_jobs" in query:
            self.rows = [{"status": "delivered", "total": 4}]
        elif "FROM media_processing_tasks" in query:
            self.row = {"queued": 2, "active": 1, "failed": 1}
        elif "FROM media_task_outputs" in query:
            self.row = {"completed_long_videos": 2, "completed_shorts": 2}
        else:
            raise AssertionError("Unexpected report query: " + query)

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class _ReportConnection:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def cursor(self):
        return _ReportCursor()


class ProductionReportTests(unittest.TestCase):
    @patch("server.today_local", return_value=date(2026, 12, 29))
    @patch("server.get_daily_usage_sync", return_value={
        "date": "2026-12-29", "requests": 2
    })
    @patch("server.connect_db", return_value=_ReportConnection())
    def test_reports_registered_completed_outputs_and_media_queue(self, *_mocks):
        report = server.production_report()
        self.assertEqual(report["completed_long_videos"], 2)
        self.assertEqual(report["completed_shorts"], 2)
        self.assertEqual(report["long_video_daily_target"], 2)
        self.assertEqual(report["shorts_daily_target"], 2)
        self.assertEqual(report["queued_media_tasks"], 2)
        self.assertEqual(report["active_media_tasks"], 1)
        self.assertEqual(report["failed_media_tasks"], 1)
        self.assertEqual(report["active_tasks"], 2)
        self.assertEqual(report["failed_tasks"], 1)
        self.assertIn("registered mux outputs", report["note"])
        self.assertNotIn("not implemented", report["note"].lower())
        self.assertIn("does not generate captions", report["note"])

    def test_report_query_counts_only_completed_final_output_stages(self):
        import inspect
        source = inspect.getsource(server.production_report)
        self.assertIn("mt.status = 'completed'", source)
        self.assertIn("mto.stage = 'mux'", source)
        self.assertIn("mto.stage = 'render_shorts'", source)
        self.assertIn("mt.finished_at IS NOT NULL", source)
        self.assertIn("Europe/Istanbul", source)
        self.assertIn("FROM production_jobs", source)
        self.assertIn("WHERE (created_at AT TIME ZONE 'Europe/Istanbul')::date = %s", source)


if __name__ == "__main__":
    unittest.main()
