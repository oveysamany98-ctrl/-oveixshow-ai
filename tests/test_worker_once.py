import unittest
from unittest.mock import AsyncMock, patch

import worker


class OneShotWorkerTests(unittest.IsolatedAsyncioTestCase):
    @patch("worker.server.ensure_schema_sync")
    @patch("worker.server.recover_stale_media_tasks_sync", return_value=0)
    @patch("worker.server.claim_media_task_sync", return_value=None)
    async def test_once_exits_when_queue_is_empty(
        self, claim_task, recover, ensure_schema
    ):
        await worker.run_worker(once=True)
        claim_task.assert_called_once()
        ensure_schema.assert_called_once()
        recover.assert_called_once()

    @patch("worker.server.ensure_schema_sync")
    @patch("worker.server.recover_stale_media_tasks_sync", return_value=0)
    @patch("worker.server.claim_media_task_sync")
    @patch("worker.server.process_media_task", new_callable=AsyncMock)
    async def test_once_processes_at_most_one_task(
        self, process_task, claim_task, recover, ensure_schema
    ):
        task = {
            "id": 123,
            "task_type": "assemble",
            "attempts": 1,
            "max_attempts": 2,
            "payload": {},
            "user_id": 1,
            "chat_id": 1,
        }
        claim_task.side_effect = [task, task]

        await worker.run_worker(once=True)

        claim_task.assert_called_once()
        process_task.assert_awaited_once_with(task)
        ensure_schema.assert_called_once()
        recover.assert_called_once()


if __name__ == "__main__":
    unittest.main()
