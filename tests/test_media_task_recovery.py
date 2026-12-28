"""Regression coverage for preserving already-persisted EDL outputs on worker restart."""
import unittest
from unittest.mock import patch

import server


class RecoveryCursor:
    rowcount = 2

    def __init__(self):
        self.query = ""

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        self.query = " ".join(query.lower().split())


class RecoveryConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class MediaTaskRecoveryTests(unittest.TestCase):
    def test_stale_recovery_does_not_requeue_task_with_saved_intermediate(self):
        cursor = RecoveryCursor()
        with patch.object(
            server, "connect_db", return_value=RecoveryConnection(cursor)
        ):
            recovered = server.recover_stale_media_tasks_sync()

        self.assertEqual(recovered, 2)
        self.assertIn("when result ? 'intermediate_output_media_id' then 'failed'", cursor.query)
        self.assertIn("recover the intermediate file from /media", cursor.query)
        self.assertIn("partial_output_media_ids", cursor.query)
        self.assertIn("jsonb_array_length", cursor.query)
        self.assertIn("when result ? 'intermediate_output_media_id'", cursor.query)
        self.assertNotIn("set result=", cursor.query)


if __name__ == "__main__":
    unittest.main()
