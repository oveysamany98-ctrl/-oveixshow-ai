"""Safe sandbox tests for the Telegram webhook handler.

The webhook receives synthetic Updates only. Database and outbound Telegram
send helpers are replaced with in-memory fakes, so no real user is messaged.
"""
import os
import unittest
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

import server


class FakeCursor:
    def __init__(self, db):
        self.db = db
        self.row = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        normalized = " ".join(query.lower().split())
        if normalized.startswith("select user_id, chat_id from telegram_owner"):
            self.row = self.db.owner
        elif normalized.startswith("insert into telegram_owner"):
            if self.db.owner is None:
                self.db.owner = {"user_id": params[0], "chat_id": params[1]}
            self.row = None
        else:
            raise AssertionError("Unexpected SQL in Telegram webhook sandbox: " + normalized)

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return FakeCursor(self.db)


class FakeDatabase:
    def __init__(self):
        self.owner = None

    def connect(self):
        return FakeConnection(self)


class TelegramWebhookSandboxTests(unittest.TestCase):
    TOKEN = "sandbox-only-not-a-real-telegram-token"
    USER_ID = 731002
    CHAT_ID = 731002

    def setUp(self):
        self.db = FakeDatabase()
        self.sent = []
        self.app = Starlette(routes=[Route("/telegram/webhook", server.telegram_webhook, methods=["POST"])])
        self.client = TestClient(self.app)
        self.env = patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": self.TOKEN,
                "TELEGRAM_OWNER_USER_ID": str(self.USER_ID),
                "TELEGRAM_OWNER_CHAT_ID": str(self.CHAT_ID),
            },
            clear=False,
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.schema = patch.object(server, "ensure_schema_sync")
        self.schema.start()
        self.addCleanup(self.schema.stop)
        self.connection = patch.object(server, "connect_db", side_effect=self.db.connect)
        self.connection_mock = self.connection.start()
        self.addCleanup(self.connection.stop)
        self.receipt_claim = patch.object(
            server, "claim_telegram_update_sync",
            return_value={"state": "claimed", "lease_token": "sandbox-receipt-token"},
        )
        self.receipt_claim.start()
        self.addCleanup(self.receipt_claim.stop)
        self.receipt_complete = patch.object(
            server, "complete_telegram_update_sync", return_value=True
        )
        self.receipt_complete.start()
        self.addCleanup(self.receipt_complete.stop)
        self.receipt_release = patch.object(
            server, "release_telegram_update_sync", return_value=True
        )
        self.receipt_release.start()
        self.addCleanup(self.receipt_release.stop)

        async def capture_menu(chat_id, message):
            self.sent.append(("menu", chat_id, message))

        async def capture_send(chat_id, message, reply_markup=None):
            self.sent.append(("message", chat_id, message))

        async def forbidden_real_telegram_call(*_args, **_kwargs):
            raise AssertionError("Real Telegram API calls are forbidden in this test")

        self.menu = patch.object(server, "telegram_send_menu", side_effect=capture_menu)
        self.menu.start()
        self.addCleanup(self.menu.stop)
        self.send = patch.object(server, "telegram_send", side_effect=capture_send)
        self.send.start()
        self.addCleanup(self.send.stop)
        self.telegram_call = patch.object(server, "telegram_call", side_effect=forbidden_real_telegram_call)
        self.telegram_call_mock = self.telegram_call.start()
        self.addCleanup(self.telegram_call.stop)

    def post_update(self, update, secret=None):
        supplied = secret if secret is not None else server.telegram_secret(self.TOKEN)
        return self.client.post(
            "/telegram/webhook",
            json=update,
            headers={"x-telegram-bot-api-secret-token": supplied},
        )

    def private_start_update(self):
        return {
            "update_id": 81234001,
            "message": {
                "message_id": 1,
                "from": {"id": self.USER_ID, "is_bot": False},
                "chat": {"id": self.CHAT_ID, "type": "private"},
                "date": 1,
                "text": "/start",
            },
        }

    def test_valid_private_start_claims_owner_and_uses_stubbed_reply(self):
        response = self.post_update(self.private_start_update())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})
        self.assertEqual(self.db.owner, {"user_id": self.USER_ID, "chat_id": self.CHAT_ID})
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0][0:2], ("menu", self.CHAT_ID))
        self.telegram_call_mock.assert_not_called()

    def test_completed_duplicate_update_is_acknowledged_without_reprocessing(self):
        with patch.object(
            server, "claim_telegram_update_sync", return_value={"state": "completed"}
        ):
            response = self.post_update(self.private_start_update())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True, "duplicate": True})
        self.assertIsNone(self.db.owner)
        self.assertEqual(self.sent, [])

    def test_invalid_webhook_secret_is_rejected_before_database_access(self):
        response = self.post_update(self.private_start_update(), secret="invalid")
        self.assertEqual(response.status_code, 401)
        self.connection_mock.assert_not_called()
        self.assertEqual(self.sent, [])

    def test_group_update_is_ignored_without_database_or_outbound_message(self):
        update = self.private_start_update()
        update["message"]["chat"] = {"id": -100987, "type": "group"}
        response = self.post_update(update)
        self.assertEqual(response.status_code, 200)
        self.connection_mock.assert_not_called()
        self.assertEqual(self.sent, [])
        self.telegram_call_mock.assert_not_called()

    def test_non_owner_private_update_is_denied_without_real_send(self):
        self.db.owner = {"user_id": 1001, "chat_id": 1001}
        update = self.private_start_update()
        update["message"]["text"] = "hello"
        response = self.post_update(update)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("دسترسی", self.sent[0][2])
        self.telegram_call_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
