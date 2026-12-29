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
