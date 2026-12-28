"""Real-Postgres crash/retry tests for atomic assemble and mux output checkpoints."""
import asyncio
import os
import unittest
import uuid
from unittest.mock import AsyncMock, patch

import server


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL is required for real PostgreSQL integration")
class MediaTaskOutputIdempotencyTests(unittest.TestCase):
    def test_assemble_and_mux_resume_after_checkpointed_worker_crash(self):
        server.ensure_schema_sync()
        for task_type in ("assemble", "mux"):
            with self.subTest(task_type=task_type):
                payload = (
                    {"media_ids": [1], "output_name": "resume_assemble.mp4"}
                    if task_type == "assemble"
                    else {"video_media_id": 1, "narration_media_id": 2, "output_name": "resume_mux.mp4"}
                )
                user_id = 987650001
                chat_id = 987650001
                task_id = server.enqueue_media_task_sync(task_type, payload, user_id, chat_id)
                object_keys = []
                try:
                    first_claim = server.claim_media_task_sync()
                    self.assertEqual(first_claim["id"], task_id)
                    first_token = str(first_claim["lease_token"])
                    object_key = f"outputs/tasks/{task_id}/{first_token}.mp4"
                    object_keys.append(object_key)

                    first = server._register_media_task_output(
                        object_key, f"{task_type}.mp4", 12345, user_id, chat_id,
                        f"{task_type} test output", "Postgres crash-recovery integration test",
                        task_id=task_id, lease_token=first_token,
                    )
                    # Repeating the same registration is idempotent: one media row,
                    # one production job, and the same checkpointed IDs.
                    repeated = server._register_media_task_output(
                        object_key, f"{task_type}.mp4", 12345, user_id, chat_id,
                        f"{task_type} test output", "Postgres crash-recovery integration test",
                        task_id=task_id, lease_token=first_token,
                    )
                    self.assertEqual(first["output_media_id"], repeated["output_media_id"])
                    self.assertEqual(first["production_job_id"], repeated["production_job_id"])

                    # Simulate process death after the atomic output/checkpoint commit
                    # but before finish_media_task_sync could mark the task completed.
                    with server.connect_db() as conn:
                        with conn.cursor() as cur:
                            cur.execute(
                                """UPDATE media_processing_tasks
                                   SET locked_at=NOW()-INTERVAL '6 minutes'
                                   WHERE id=%s""",
                                (task_id,),
                            )
                    self.assertGreaterEqual(server.recover_stale_media_tasks_sync(), 1)
                    with server.connect_db() as conn:
                        with conn.cursor() as cur:
                            cur.execute(
                                "UPDATE media_processing_tasks SET available_at=NOW()-INTERVAL '1 second' WHERE id=%s",
                                (task_id,),
                            )

                    second_claim = server.claim_media_task_sync()
                    self.assertEqual(second_claim["id"], task_id)
                    self.assertNotEqual(str(second_claim["lease_token"]), first_token)
                    self.assertEqual(
                        int(second_claim["result"]["output_media_id"]),
                        int(first["output_media_id"]),
                    )

                    # The previous worker cannot register after its lease is reclaimed.
                    with self.assertRaises(server.MediaTaskLeaseLost):
                        server._register_media_task_output(
                            object_key, f"{task_type}.mp4", 99999, user_id, chat_id,
                            "stale overwrite", "must be fenced",
                            task_id=task_id, lease_token=first_token,
                        )

                    with patch.object(server, "notify_media_task", new=AsyncMock()):
                        asyncio.run(server.process_media_task(second_claim))

                    with server.connect_db() as conn:
                        with conn.cursor() as cur:
                            cur.execute(
                                """SELECT status, result FROM media_processing_tasks WHERE id=%s""",
                                (task_id,),
                            )
                            final_task = cur.fetchone()
                            cur.execute(
                                "SELECT COUNT(*) AS n FROM media_objects WHERE object_key=%s",
                                (object_key,),
                            )
                            media_count = cur.fetchone()["n"]
                            cur.execute(
                                "SELECT COUNT(*) AS n FROM production_jobs WHERE media_object_id=%s",
                                (first["output_media_id"],),
                            )
                            job_count = cur.fetchone()["n"]
                    self.assertEqual(final_task["status"], "completed")
                    self.assertEqual(int(final_task["result"]["output_media_id"]), int(first["output_media_id"]))
                    self.assertEqual(media_count, 1)
                    self.assertEqual(job_count, 1)
                finally:
                    with server.connect_db() as conn:
                        with conn.cursor() as cur:
                            cur.execute("DELETE FROM media_processing_tasks WHERE id=%s", (task_id,))
                            if object_keys:
                                cur.execute("DELETE FROM media_objects WHERE object_key = ANY(%s)", (object_keys,))


if __name__ == "__main__":
    unittest.main()
