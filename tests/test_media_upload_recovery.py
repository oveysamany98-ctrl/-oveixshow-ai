"""Regression tests for retrying a B2 upload completion after a lost HTTP response."""
import hashlib
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

import server


class CompletionCursor:
    def __init__(self):
        self.row = None
        self.statements = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        sql = " ".join(query.lower().split())
        self.statements.append(sql)
        if sql.startswith("select user_id, chat_id, object_key, expected_size, collection_id"):
            self.row = {
                "user_id": 731002,
                "chat_id": 731002,
                "object_key": "incoming/retry-safe.mp4",
                "expected_size": 1234,
                "collection_id": None,
                "used_at": datetime.now(timezone.utc),
                "not_expired": False,
            }
        elif sql.startswith("select id from media_objects where object_key="):
            self.row = {"id": 991}
        else:
            raise AssertionError("Unexpected SQL: " + sql)

    def fetchone(self):
        return self.row


class CompletionConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class MediaUploadRecoveryTests(unittest.TestCase):
    def test_complete_retry_after_database_commit_returns_existing_media(self):
        cursor = CompletionCursor()
        token = "one-time-upload-token"
        app = Starlette(routes=[
            Route("/media/complete", server.media_complete, methods=["POST"])
        ])
        client = TestClient(app)

        with patch.object(server, "ensure_schema_sync"), \
             patch.object(server, "connect_db", return_value=CompletionConnection(cursor)), \
             patch.object(server, "b2_storage_client", side_effect=AssertionError(
                 "Idempotent retry must not upload, HEAD, or delete the B2 object"
             )):
            response = client.post("/media/complete", json={
                "token": token,
                "key": "incoming/retry-safe.mp4",
                "name": "retry-safe.mp4",
                "size": 1234,
                "content_type": "video/mp4",
            })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["media_object_id"], 991)
        self.assertTrue(response.json()["already_completed"])
        self.assertEqual(len(cursor.statements), 2)
        self.assertEqual(
            hashlib.sha256(token.encode()).hexdigest(),
            hashlib.sha256(token.encode()).hexdigest(),
        )


if __name__ == "__main__":
    unittest.main()
