import unittest

import server


class MediaQueueContractTest(unittest.TestCase):
    def test_queue_schema_and_worker_are_registered(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS media_processing_tasks", server.SCHEMA_SQL)
        import inspect
        self.assertIn("FOR UPDATE SKIP LOCKED", inspect.getsource(server.claim_media_task_sync))
        self.assertTrue(callable(server.start_media_worker))
        self.assertTrue(callable(server.stop_media_worker))

    def test_only_supported_task_types_are_accepted(self):
        with self.assertRaises(ValueError):
            server.enqueue_media_task_sync("publish_to_youtube", {}, 1, 1)

    def test_terminal_status_validation_happens_before_database_access(self):
        with self.assertRaises(ValueError):
            server.finish_media_task_sync(1, "unknown")

    def test_postgres_queue_round_trip(self):
        server.ensure_schema_sync()
        task_id = server.enqueue_media_task_sync(
            "assemble", {"media_ids": [12345]}, 987654321, 987654321
        )
        try:
            task = server.claim_media_task_sync()
            self.assertIsNotNone(task)
            self.assertEqual(task["id"], task_id)
            self.assertEqual(task["task_type"], "assemble")
            self.assertEqual(task["payload"]["media_ids"], [12345])
            server.finish_media_task_sync(
                task_id, "completed", {"success": True, "output_media_id": 12346},
                lease_token=str(task["lease_token"]),
            )
            with server.connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT status, result FROM media_processing_tasks WHERE id=%s",
                        (task_id,),
                    )
                    saved = cur.fetchone()
            self.assertEqual(saved["status"], "completed")
            self.assertTrue(saved["result"]["success"])
        finally:
            with server.connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM media_processing_tasks WHERE id=%s", (task_id,))

    def test_assemble_and_mux_output_checkpoints_are_idempotent_and_worker_recovers(self):
        import asyncio
        import uuid
        from unittest.mock import AsyncMock, patch

        server.ensure_schema_sync()
        scenarios = (
            ("assemble", {"media_ids": [12345]}, "assemble.mp4"),
            ("mux", {"video_media_id": 12345, "narration_media_id": 12346}, "mux.mp4"),
        )
        for offset, (task_type, payload, key_name) in enumerate(scenarios):
            task_id = server.enqueue_media_task_sync(
                task_type, payload, 987654330 + offset, 987654330 + offset
            )
            output_id = None
            job_id = None
            try:
                first_lease = str(uuid.uuid4())
                with server.connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """UPDATE media_processing_tasks
                               SET status='running', attempts=1, lease_token=%s::uuid,
                                   locked_at=NOW()
                               WHERE id=%s""",
                            (first_lease, task_id),
                        )
                object_key = f"outputs/tasks/{task_id}/{key_name}"
                first = server._register_media_task_output(
                    object_key, f"task-{task_id}.mp4", 4096,
                    987654330 + offset, 987654330 + offset,
                    f"{task_type} checkpoint test", "atomic checkpoint regression",
                    task_id=task_id, lease_token=first_lease,
                )
                second = server._register_media_task_output(
                    object_key, f"task-{task_id}.mp4", 4096,
                    987654330 + offset, 987654330 + offset,
                    f"{task_type} checkpoint test", "atomic checkpoint regression",
                    task_id=task_id, lease_token=first_lease,
                )
                self.assertEqual(first["output_media_id"], second["output_media_id"])
                self.assertEqual(first["production_job_id"], second["production_job_id"])
                output_id = first["output_media_id"]
                job_id = first["production_job_id"]

                # Simulate a process crash after Neon committed the output but
                # before finish_media_task_sync could mark the task completed.
                second_lease = str(uuid.uuid4())
                with server.connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """UPDATE media_processing_tasks
                               SET status='running', attempts=2, lease_token=%s::uuid,
                                   locked_at=NOW()
                               WHERE id=%s""",
                            (second_lease, task_id),
                        )
                        cur.execute(
                            """SELECT id, task_type, payload, user_id, chat_id,
                                      attempts, max_attempts, lease_token, result
                               FROM media_processing_tasks WHERE id=%s""",
                            (task_id,),
                        )
                        recovered_task = cur.fetchone()
                with patch.object(server, "media_task_heartbeat", new=AsyncMock()), \\
                     patch.object(server, "notify_media_task", new=AsyncMock()), \\
                     patch.object(server, "assemble_video_from_media") as assemble_mock, \\
                     patch.object(server, "mux_narration_and_subtitles") as mux_mock:
                    asyncio.run(server.process_media_task(recovered_task))
                assemble_mock.assert_not_called()
                mux_mock.assert_not_called()
                with server.connect_db() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """SELECT status, result FROM media_processing_tasks
                               WHERE id=%s""",
                            (task_id,),
                        )
                        saved = cur.fetchone()
                        cur.execute(
                            "SELECT COUNT(*) AS count FROM media_objects WHERE object_key=%s",
                            (object_key,),
                        )
                        media_count = cur.fetchone()["count"]
                        cur.execute(
                            "SELECT COUNT(*) AS count FROM production_jobs WHERE media_object_id=%s",
                            (output_id,),
                        )
                        job_count = cur.fetchone()["count"]
                self.assertEqual(saved["status"], "completed")
                self.assertEqual(saved["result"]["output_media_id"], output_id)
                self.assertEqual(media_count, 1)
                self.assertEqual(job_count, 1)
            finally:
                with server.connect_db() as conn:
                    with conn.cursor() as cur:
                        if output_id:
                            cur.execute("DELETE FROM production_jobs WHERE media_object_id=%s", (output_id,))
                            cur.execute("DELETE FROM media_objects WHERE id=%s", (output_id,))
                        cur.execute("DELETE FROM media_processing_tasks WHERE id=%s", (task_id,))

    def test_stale_task_recovery_and_attempt_limit(self):
        server.ensure_schema_sync()
        first_id = server.enqueue_media_task_sync("assemble", {"media_ids": [1]}, 987654322, 987654322)
        second_id = server.enqueue_media_task_sync("mux", {"video_media_id": 1, "narration_media_id": 2}, 987654322, 987654322)
        try:
            with server.connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """UPDATE media_processing_tasks
                           SET status='running', attempts=1, locked_at=NOW() - INTERVAL '2 hours'
                           WHERE id=%s""",
                        (first_id,),
                    )
                    cur.execute(
                        """UPDATE media_processing_tasks
                           SET status='running', attempts=max_attempts, locked_at=NOW() - INTERVAL '2 hours'
                           WHERE id=%s""",
                        (second_id,),
                    )
            recovered = server.recover_stale_media_tasks_sync()
            self.assertGreaterEqual(recovered, 2)
            with server.connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT id, status FROM media_processing_tasks WHERE id IN (%s, %s)",
                        (first_id, second_id),
                    )
                    statuses = {row["id"]: row["status"] for row in cur.fetchall()}
            self.assertEqual(statuses[first_id], "queued")
            self.assertEqual(statuses[second_id], "failed")
        finally:
            with server.connect_db() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM media_processing_tasks WHERE id IN (%s, %s)", (first_id, second_id))

    def test_persistent_queue_commands_exist(self):
        import inspect
        source = inspect.getsource(server.telegram_webhook_impl)
        self.assertIn('command_name == "/assemble"', source)
        self.assertIn('command_name == "/mux"', source)
        self.assertIn('command_name == "/queue"', source)
        self.assertIn('partial_output_media_ids', source)
        self.assertIn('checkpoint_outputs', source)
        self.assertIn('output_media_id', source)
        self.assertIn('media_download:', source)


if __name__ == "__main__":
    unittest.main()
