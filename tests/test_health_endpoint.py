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


if __name__ == "__main__":
    unittest.main()