"""Fencing tests for media worker leases."""
import unittest
from unittest.mock import patch

import server


class Cursor:
    def __init__(self, rowcount=1, row=None):
        self.rowcount = rowcount
        self.row = row
        self.query = ""
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        self.query = " ".join(query.split())
        self.params = params

    def fetchone(self):
        return self.row


class Connection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class MediaTaskLeaseTests(unittest.TestCase):
    def test_claim_assigns_a_fresh_uuid_lease_and_returns_it(self):
        cursor = Cursor(row={
            "id": 7, "task_type": "assemble", "payload": {},
            "user_id": 1, "chat_id": 2, "attempts": 1,
            "max_attempts": 2, "lease_token": "fenced-token",
        })
        with patch.object(server, "connect_db", return_value=Connection(cursor)), \
             patch.object(server.uuid, "uuid4", return_value="fenced-token"):
            task = server.claim_media_task_sync()
        self.assertEqual(task["lease_token"], "fenced-token")
        self.assertIn("lease_token = %s::uuid", cursor.query)
        self.assertIn("FOR UPDATE SKIP LOCKED", cursor.query)
        self.assertIn("available_at <= NOW()", cursor.query)
        self.assertIn("task.result", cursor.query)
        self.assertEqual(cursor.params, ("fenced-token",))

    def test_finish_requires_current_running_lease_and_clears_token(self):
        cursor = Cursor(rowcount=1)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            server.finish_media_task_sync(
                7, "completed", {"success": True}, None, "current-token"
            )
        self.assertIn("status='running'", cursor.query)
        self.assertIn("lease_token=%s::uuid", cursor.query)
        self.assertIn("lease_token=NULL", cursor.query)
        self.assertEqual(cursor.params[-1], "current-token")

    def test_retry_requeue_uses_bounded_exponential_backoff(self):
        cursor = Cursor(rowcount=1)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            server.finish_media_task_sync(
                7, "queued", {"success": False}, "temporary failure", "current-token"
            )
        self.assertIn("available_at=CASE", cursor.query)
        self.assertIn("make_interval", cursor.query)
        self.assertEqual(cursor.params[0], "queued")
        self.assertEqual(cursor.params[4], "queued")

    def test_stale_worker_cannot_commit_after_lease_was_reclaimed(self):
        cursor = Cursor(rowcount=0)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            with self.assertRaises(server.MediaTaskLeaseLost):
                server.finish_media_task_sync(
                    7, "completed", {"success": True}, None, "old-token"
                )

    def test_heartbeat_is_fenced_to_the_current_token(self):
        cursor = Cursor(rowcount=1)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            updated = server.heartbeat_media_task_sync(7, "current-token")
        self.assertEqual(updated, 1)
        self.assertIn("lease_token=%s::uuid", cursor.query)
        self.assertEqual(cursor.params, (7, "current-token"))

    def test_heartbeat_from_old_worker_cannot_refresh_new_lease(self):
        cursor = Cursor(rowcount=0)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            updated = server.heartbeat_media_task_sync(7, "old-token")
        self.assertEqual(updated, 0)


if __name__ == "__main__":
    unittest.main()
