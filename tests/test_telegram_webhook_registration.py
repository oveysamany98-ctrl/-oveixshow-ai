import os
import unittest
from unittest.mock import AsyncMock, patch

import server


class TelegramWebhookRegistrationTest(unittest.IsolatedAsyncioTestCase):
    async def test_registers_and_verifies_render_staging_url(self):
        expected_url = "https://oveixshow-ai-staging.onrender.com/telegram/webhook"
        with patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "test-token-never-log",
                "RENDER_EXTERNAL_URL": "https://oveixshow-ai-staging.onrender.com",
            },
            clear=True,
        ):
            with patch(
                "server.telegram_call",
                new_callable=AsyncMock,
                side_effect=[
                    True,
                    {"url": expected_url, "pending_update_count": 0},
                ],
            ) as telegram_call:
                result = await server.register_telegram_webhook()

        self.assertTrue(result)
        self.assertEqual(telegram_call.await_count, 2)
        method, payload = telegram_call.await_args_list[0].args
        self.assertEqual(method, "setWebhook")
        self.assertEqual(payload["url"], expected_url)
        self.assertEqual(payload["allowed_updates"], ["message", "callback_query"])
        self.assertFalse(payload["drop_pending_updates"])
        self.assertNotIn("test-token-never-log", repr(payload))

        verify_method, verify_payload = telegram_call.await_args_list[1].args
        self.assertEqual(verify_method, "getWebhookInfo")
        self.assertEqual(verify_payload, {})

    async def test_missing_render_url_never_falls_back_to_production(self):
        with patch.dict(
            os.environ,
            {"TELEGRAM_BOT_TOKEN": "test-token-never-log"},
            clear=True,
        ):
            with patch("server.telegram_call", new_callable=AsyncMock) as telegram_call:
                with self.assertLogs(level="ERROR") as captured:
                    result = await server.register_telegram_webhook()

        self.assertFalse(result)
        telegram_call.assert_not_awaited()
        self.assertIn("RENDER_EXTERNAL_URL", " ".join(captured.output))
        self.assertNotIn("oveixshow-ai.onrender.com", " ".join(captured.output))

    async def test_api_failure_is_reported_without_logging_token(self):
        with patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "test-token-never-log",
                "RENDER_EXTERNAL_URL": "https://oveixshow-ai-staging.onrender.com",
            },
            clear=True,
        ):
            with patch(
                "server.telegram_call",
                new_callable=AsyncMock,
                side_effect=RuntimeError("sensitive request URL"),
            ):
                with self.assertLogs(level="ERROR") as captured:
                    result = await server.register_telegram_webhook()

        self.assertFalse(result)
        log_output = " ".join(captured.output)
        self.assertIn("RuntimeError", log_output)
        self.assertNotIn("test-token-never-log", log_output)
        self.assertNotIn("sensitive request URL", log_output)


if __name__ == "__main__":
    unittest.main()
