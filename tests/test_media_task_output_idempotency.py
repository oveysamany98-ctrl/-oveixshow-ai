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
        user_id = 987650001
        chat_id = 987650001
        suffix = uuid.uuid4().hex
        source_ids = []
        task_ids = []
        output_keys = []
        with server.connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO telegram_owner (singleton, user_id, chat_id)
                       VALUES (TRUE, %s, %s)
                       ON CONFLICT (singleton) DO UPDATE
                       SET user_id=EXCLUDED.user_id, chat_id=EXCLUDED.chat_id""",
                    (user_id, chat_id),
                )
                for index, content_type in enumerate(("video/mp4", "audio/wav", "video/mp4")):
                    cur.execute(
                        """INSERT INTO media_objects
                           (user_id, chat_id, object_key, file_name, file_size, content_type)
                           VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
                        (user_id, chat_id, f"tests/{suffix}/source-{index}", f"source-{index}", 100, content_type),
                    )
                    source_ids.append(int(cur.fetchone()["id"]))

        try:
            cases = (
                ("assemble", {"media_ids": [source_ids[0]], "output_name": "resume_assemble.mp4"}, "assemble"),
                ("mux", {
                    "video_media_id": source_ids[2],
                    "narration_media_id": source_ids[1],
                    "output_name": "resume_mux.mp4",
                }, "mux"),
            )
            for task_type, payload, stage in cases:
                with self.subTest(task_type=task_type):
                    task_id = server.enqueue_media_task_sync(task_type, payload, user_id, chat_id)
                    task_ids.append(task_id)
                    first_claim = server.claim_media_task_sync()
                    self.assertEqual(first_claim["id"], task_id)
                    first_token = str(first_claim["lease_token"])
                    object_key = f"outputs/tasks/{task_id}/{first_token}.mp4"
                    output_keys.append(object_key)

                    first = server.persist_media_task_output_sync(
                        task_id, first_token, stage, 0, object_key,
                        f"{task_type}.mp4", 12345, user_id, chat_id,
                        f"{task_type} test output", "Postgres crash-recovery integration test",
                    )
                    repeated = server.persist_media_task_output_sync(
                        task_id, first_token, stage, 0, object_key,
                        f"{task_type}.mp4", 12345, user_id, chat_id,
                        f"{task_type} test output", "Postgres crash-recovery integration test",
                    )
                    self.assertEqual(first["output_media_id"], repeated["output_media_id"])
                    self.assertEqual(first["production_job_id"], repeated["production_job_id"])

                    # Simulate a process crash after the output row, production job,
                    # media_task_outputs row and task checkpoint committed atomically.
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
                    self.assertEqual(second_claim["result"]["checkpoint_stage"], stage)
                    self.assertEqual(
                        int(second_claim["result"]["checkpoint_outputs"][stage]["output_media_id"]),
                        int(first["output_media_id"]),
                    )

                    # The old lease cannot create or mutate a checkpoint after reclaim.
                    with self.assertRaises(server.MediaTaskLeaseLost):
                        server.persist_media_task_output_sync(
                            task_id, first_token, stage, 0, object_key,
                            f"{task_type}.mp4", 99999, user_id, chat_id,
                            "stale overwrite", "must be fenced",
                        )

                    # Run the real task dispatcher and the real assemble/mux
                    # functions. Their early checkpoint lookup must avoid B2/FFmpeg.
                    with patch.object(server, "notify_media_task", new=AsyncMock()), \\
                         patch.object(server, "b2_storage_client", side_effect=AssertionError("checkpoint replay must not access B2")):
                        asyncio.run(server.process_media_task(second_claim))

                    with server.connect_db() as conn:
                        with conn.cursor() as cur:
                            cur.execute(
                                "SELECT status, result FROM media_processing_tasks WHERE id=%s",
                                (task_id,),
                            )
                            final_task = cur.fetchone()
                            cur.execute(
                                """SELECT COUNT(*) AS n FROM media_task_outputs
                                   WHERE task_id=%s AND stage=%s AND output_index=0""",
                                (task_id, stage),
                            )
                            output_count = cur.fetchone()["n"]
                            cur.execute(
                                "SELECT COUNT(*) AS n FROM media_objects WHERE id=%s",
                                (first["output_media_id"],),
                            )
                            media_count = cur.fetchone()["n"]
                            cur.execute(
                                "SELECT COUNT(*) AS n FROM production_jobs WHERE media_object_id=%s",
                                (first["output_media_id"],),
                            )
                            job_count = cur.fetchone()["n"]
                    self.assertEqual(final_task["status"], "completed")
                    self.assertEqual(int(final_task["result"]["output_media_id"]), int(first["output_media_id"]))
                    self.assertEqual(output_count, 1)
                    self.assertEqual(media_count, 1)
                    self.assertEqual(job_count, 1)
        finally:
            with server.connect_db() as conn:
                with conn.cursor() as cur:
                    if task_ids:
                        cur.execute("DELETE FROM media_processing_tasks WHERE id = ANY(%s)", (task_ids,))
                    if output_keys:
                        cur.execute("DELETE FROM media_objects WHERE object_key = ANY(%s)", (output_keys,))
                    if source_ids:
                        cur.execute("DELETE FROM media_objects WHERE id = ANY(%s)", (source_ids,))
                    cur.execute(
                        "DELETE FROM telegram_owner WHERE singleton=TRUE AND user_id=%s AND chat_id=%s",
                        (user_id, chat_id),
                    )


if __name__ == "__main__":
    unittest.main()
