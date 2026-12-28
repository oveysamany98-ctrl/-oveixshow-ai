"""Safety tests for B2 orphan reconciliation and guarded deletion."""
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import server


class Cursor:
    def __init__(self, registered, active):
        self.registered = registered
        self.active = active
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        sql = " ".join(query.lower().split())
        if sql == "select object_key from media_objects":
            self.rows = [{"object_key": key} for key in self.registered]
        elif sql.startswith("select object_key from media_upload_tokens"):
            self.rows = [{"object_key": key} for key in self.active]
        else:
            raise AssertionError("Unexpected SQL: " + sql)

    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class B2:
    def __init__(self, objects, truncated=False):
        self.objects = objects
        self.truncated = truncated
        self.deleted = []
        self.calls = []
        self.on_list = None

    def list_objects_v2(self, **kwargs):
        self.calls.append(kwargs)
        if self.on_list:
            self.on_list()
            self.on_list = None
        prefix = kwargs["Prefix"]
        return {
            "Contents": [item for item in self.objects if item["Key"].startswith(prefix)],
            "IsTruncated": self.truncated,
            "NextContinuationToken": "next" if self.truncated else None,
        }

    def delete_object(self, **kwargs):
        self.deleted.append(kwargs["Key"])


class B2OrphanReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.old = datetime.now(timezone.utc) - timedelta(days=10)
        self.young = datetime.now(timezone.utc) - timedelta(hours=2)
        self.objects = [
            {"Key": "incoming/orphan.mp4", "Size": 100, "LastModified": self.old},
            {"Key": "incoming/registered.mp4", "Size": 100, "LastModified": self.old},
            {"Key": "incoming/active.mp4", "Size": 100, "LastModified": self.old},
            {"Key": "outputs/young.mp4", "Size": 100, "LastModified": self.young},
            {"Key": "other/do-not-touch.bin", "Size": 100, "LastModified": self.old},
        ]
        self.b2 = B2(self.objects)
        self.cursor = Cursor(
            registered={"incoming/registered.mp4"},
            active={"incoming/active.mp4"},
        )
        self.patches = [
            patch.object(server, "ensure_schema_sync"),
            patch.object(server, "connect_db", return_value=Connection(self.cursor)),
            patch.object(server, "b2_storage_client", return_value=(self.b2, "bucket")),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def test_dry_run_only_reports_old_unreferenced_managed_prefix_objects(self):
        result = server.reconcile_b2_orphan_objects_sync(dry_run=True)
        self.assertTrue(result["success"])
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["deletion_performed"])
        self.assertEqual([item["key"] for item in result["candidates"]], ["incoming/orphan.mp4"])
        self.assertEqual(self.b2.deleted, [])

    def test_delete_requires_explicit_environment_opt_in(self):
        with patch.dict(os.environ, {"MEDIA_B2_ORPHAN_CLEANUP_ENABLED": "false"}):
            with self.assertRaisesRegex(RuntimeError, "deletion is disabled"):
                server.reconcile_b2_orphan_objects_sync(dry_run=False)
        self.assertEqual(self.b2.deleted, [])

    def test_opt_in_deletes_only_verified_candidates(self):
        with patch.dict(os.environ, {"MEDIA_B2_ORPHAN_CLEANUP_ENABLED": "true"}):
            result = server.reconcile_b2_orphan_objects_sync(dry_run=False)
        self.assertTrue(result["success"])
        self.assertEqual(self.b2.deleted, ["incoming/orphan.mp4"])
        self.assertEqual(result["deleted_count"], 1)

    def test_deletion_is_bounded_to_one_hundred_objects_per_pass(self):
        self.b2.objects = [
            {
                "Key": f"outputs/orphan-{index}.mp4",
                "Size": 100,
                "LastModified": self.old,
            }
            for index in range(105)
        ]
        with patch.dict(os.environ, {"MEDIA_B2_ORPHAN_CLEANUP_ENABLED": "true"}):
            result = server.reconcile_b2_orphan_objects_sync(dry_run=False)
        self.assertEqual(result["candidate_count"], 105)
        self.assertEqual(result["deleted_count"], 100)
        self.assertEqual(len(self.b2.deleted), 100)
        self.assertTrue(result["more_candidates_remain"])

    def test_new_neon_reference_added_during_scan_is_not_deleted(self):
        self.b2.on_list = lambda: self.cursor.registered.add("incoming/orphan.mp4")
        with patch.dict(os.environ, {"MEDIA_B2_ORPHAN_CLEANUP_ENABLED": "true"}):
            result = server.reconcile_b2_orphan_objects_sync(dry_run=False)
        self.assertEqual(self.b2.deleted, [])
        self.assertEqual(result["deleted_count"], 0)
        self.assertEqual(result["skipped_new_references"], ["incoming/orphan.mp4"])

    def test_incomplete_listing_never_deletes(self):
        self.b2.truncated = True
        with patch.dict(os.environ, {"MEDIA_B2_ORPHAN_CLEANUP_ENABLED": "true"}):
            result = server.reconcile_b2_orphan_objects_sync(
                dry_run=False, max_objects=1
            )
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "listing_incomplete_or_scan_limit_reached")
        self.assertEqual(self.b2.deleted, [])


if __name__ == "__main__":
    unittest.main()
