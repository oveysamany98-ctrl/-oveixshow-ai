"""Synthetic Telegram -> PostgreSQL queue contract -> one-shot worker -> delivery notice.

All Telegram API sends, database access, and media processing are stubbed. This
validates the cross-component hand-off only; the real CPU TTS/FFmpeg render is
covered by the separate Parisa video E2E workflow.
"""
import json
import os
import unittest
from unittest.mock import AsyncMock, patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

import server
import worker


class QueueCursor:
    def __init__(self, db):
        self.db = db
        self.row = None
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        sql = " ".join(query.lower().split())
        if sql.startswith("select user_id, chat_id from telegram_owner"):
            self.row = self.db.owner
        elif sql.startswith("select id, status, rough_cut_task_id from telegram_clip_collections"):
            self.row = dict(self.db.collection)
        elif sql.startswith("select m.id, m.content_type from telegram_clip_collection_items"):
            self.rows = list(self.db.clips)
        elif sql.startswith("insert into media_processing_tasks"):
            payload, user_id, chat_id = params
            self.db.task = {
                "id": self.db.task_id, "task_type": "assemble",
                "payload": json.loads(payload), "user_id": user_id,
                "chat_id": chat_id, "attempts": 1, "max_attempts": 2,
            }
            self.row = {"id": self.db.task_id}
        elif sql.startswith("update telegram_clip_collections set rough_cut_task_id"):
            self.db.collection["rough_cut_task_id"] = params[0]
            self.row = None
        else:
            raise AssertionError("Unexpected SQL in Telegram-to-worker sandbox: " + sql)

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class QueueConnection:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return QueueCursor(self.db)


class QueueDatabase:
    def __init__(self):
        self.owner = {"user_id": 731002, "chat_id": 731002}
        self.collection = {"id": 44, "status": "ready", "rough_cut_task_id": None}
        self.clips = [
            {"id": 301, "content_type": "video/mp4"},
            {"id": 302, "content_type": "video/mp4"},
        ]
        self.task_id = 777
        self.task = None

    def connect(self):
        return QueueConnection(self)


class TelegramWorkerIntegrationTests(unittest.IsolatedAsyncioTestCase):
    TOKEN = "integration-sandbox-not-a-real-token"

    async def test_private_telegram_command_reaches_worker_and_download_notice(self):
        db = QueueDatabase()
        sent = []
        app = Starlette(routes=[
            Route("/telegram/webhook", server.telegram_webhook, methods=["POST"])
        ])
        client = TestClient(app)

        async def capture_send(chat_id, message, reply_markup=None):
            sent.append((chat_id, message, reply_markup))

        async def synthetic_render(task):
            self.assertEqual(task["id"], db.task_id)
            self.assertEqual(task["task_type"], "assemble")
            self.assertEqual(task["payload"]["media_ids"], [301, 302])
            await server.notify_media_task(
                task["chat_id"], "خروجی آزمایشی آماده شد.",
                reply_markup={"inline_keyboard": [[
                    {"text": "⬇️ دریافت فایل آزمایشی", "callback_data": "media_download:990"}
                ]]},
            )

        update = {
            "update_id": 991,
            "message": {
                "message_id": 1,
                "from": {"id": 731002, "is_bot": False},
                "chat": {"id": 731002, "type": "private"},
                "text": "clip_rough_cut",
            },
        }
        with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": self.TOKEN}, clear=False), \
             patch.object(server, "ensure_schema_sync"), \
             patch.object(server, "connect_db", side_effect=db.connect), \
             patch.object(server, "claim_telegram_update_sync", return_value={"state": "claimed", "lease_token": "integration-receipt-token"}), \
             patch.object(server, "complete_telegram_update_sync", return_value=True), \
             patch.object(server, "release_telegram_update_sync", return_value=True), \
             patch.object(server, "telegram_send", new=AsyncMock(side_effect=capture_send)), \
             patch.object(server, "telegram_call", new=AsyncMock(side_effect=AssertionError("Real Telegram API forbidden"))):
            response = client.post(
                "/telegram/webhook", json=update,
                headers={"x-telegram-bot-api-secret-token": server.telegram_secret(self.TOKEN)},
            )
            self.assertEqual(response.status_code, 200)
            self.assertIsNotNone(db.task)
            self.assertEqual(db.collection["rough_cut_task_id"], db.task_id)
            self.assertIn("در صف ثبت شد", sent[-1][1])

            with patch.object(worker.server, "ensure_schema_sync"), \
                 patch.object(worker.server, "recover_stale_media_tasks_sync", return_value=0), \
                 patch.object(worker.server, "claim_media_task_sync", side_effect=lambda: db.task), \
                 patch.object(worker.server, "process_media_task", new=AsyncMock(side_effect=synthetic_render)) as process:
                await worker.run_worker(once=True)
                process.assert_awaited_once_with(db.task)

        delivery = next(item for item in sent if item[1] == "خروجی آزمایشی آماده شد.")
        self.assertEqual(delivery[0], 731002)
        self.assertEqual(
            delivery[2]["inline_keyboard"][0][0]["callback_data"],
            "media_download:990",
        )


if __name__ == "__main__":
    unittest.main()
