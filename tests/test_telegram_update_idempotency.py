"""Telegram update receipt idempotency tests."""
import unittest
from unittest.mock import patch

import server


class Cursor:
    def __init__(self, fetches=(), rowcount=1):
        self.fetches = list(fetches)
        self.rowcount = rowcount
        self.queries = []
        self.params = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        self.queries.append(" ".join(query.split()))
        self.params.append(params)

    def fetchone(self):
        return self.fetches.pop(0) if self.fetches else None


class Connection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class TelegramUpdateIdempotencyTests(unittest.TestCase):
    def test_first_delivery_claims_update_with_unique_lease(self):
        cursor = Cursor(fetches=[{"update_id": 123}])
        with patch.object(server, "connect_db", return_value=Connection(cursor)), \
             patch.object(server.uuid, "uuid4", return_value="receipt-token"):
            claim = server.claim_telegram_update_sync(123)
        self.assertEqual(claim, {"state": "claimed", "lease_token": "receipt-token"})
        self.assertIn("ON CONFLICT (update_id) DO NOTHING", cursor.queries[0])

    def test_completed_duplicate_is_acknowledged_without_reprocessing(self):
        cursor = Cursor(fetches=[None, None, {"status": "completed"}])
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            claim = server.claim_telegram_update_sync(123)
        self.assertEqual(claim["state"], "completed")

    def test_recent_processing_duplicate_is_not_claimed(self):
        cursor = Cursor(fetches=[None, None, {"status": "processing"}])
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            claim = server.claim_telegram_update_sync(123)
        self.assertEqual(claim["state"], "busy")

    def test_abandoned_receipt_can_be_reclaimed_after_thirty_minutes(self):
        cursor = Cursor(fetches=[None, {"update_id": 123}])
        with patch.object(server, "connect_db", return_value=Connection(cursor)), \
             patch.object(server.uuid, "uuid4", return_value="new-token"):
            claim = server.claim_telegram_update_sync(123)
        self.assertEqual(claim, {"state": "claimed", "lease_token": "new-token"})
        self.assertIn("INTERVAL '30 minutes'", cursor.queries[1])

    def test_completion_is_fenced_to_receipt_lease(self):
        cursor = Cursor(rowcount=1)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            completed = server.complete_telegram_update_sync(123, "receipt-token")
        self.assertTrue(completed)
        self.assertIn("lease_token=%s::uuid", cursor.queries[0])

    def test_old_receipt_lease_cannot_delete_reclaimed_receipt(self):
        cursor = Cursor(rowcount=0)
        with patch.object(server, "connect_db", return_value=Connection(cursor)):
            released = server.release_telegram_update_sync(123, "old-token")
        self.assertFalse(released)


if __name__ == "__main__":
    unittest.main()
