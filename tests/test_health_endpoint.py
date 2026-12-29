import asyncio
import json
import unittest

import server


class HealthEndpointTests(unittest.TestCase):
    def test_healthz_returns_minimal_liveness_payload(self):
        response = asyncio.run(server.healthz(None))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.body), {"ok": True})
        self.assertNotIn(b"DATABASE_URL", response.body)
        self.assertNotIn(b"TELEGRAM_BOT_TOKEN", response.body)

    def test_healthz_is_exempt_from_api_key_middleware(self):
        sent = []

        async def downstream(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"liveness-ok"})

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            sent.append(message)

        scope = {"type": "http", "path": "/healthz", "headers": []}
        middleware = server.MCPAPIKeyMiddleware(downstream)
        asyncio.run(middleware(scope, receive, send))
        self.assertEqual(sent[0]["status"], 200)
        self.assertEqual(sent[1]["body"], b"liveness-ok")


if __name__ == "__main__":
    unittest.main()