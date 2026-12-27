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

    def test_persistent_queue_commands_exist(self):
        import inspect
        source = inspect.getsource(server.telegram_webhook)
        self.assertIn('command_name == "/assemble"', source)
        self.assertIn('command_name == "/mux"', source)
        self.assertIn('command_name == "/queue"', source)


if __name__ == "__main__":
    unittest.main()
