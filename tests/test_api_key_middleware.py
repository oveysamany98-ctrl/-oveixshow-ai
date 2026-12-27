import asyncio
import os
import unittest
from unittest.mock import patch

from starlette.responses import Response

from server import MCPAPIKeyMiddleware


class MCPAPIKeyMiddlewareTest(unittest.TestCase):
    def run_request(self, headers, configured_key="test-secret"):
        reached = []

        async def inner_app(scope, receive, send):
            reached.append(True)
            response = Response(status_code=204)
            await response(scope, receive, send)

        middleware = MCPAPIKeyMiddleware(inner_app)
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/mcp",
            "raw_path": b"/mcp",
            "query_string": b"",
            "headers": headers,
            "server": ("testserver", 80),
            "client": ("127.0.0.1", 12345),
        }
        messages = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            messages.append(message)

        with patch.dict(os.environ, {"MCP_API_KEY": configured_key}, clear=False):
            asyncio.run(middleware(scope, receive, send))

        status = next(
            message["status"]
            for message in messages
            if message["type"] == "http.response.start"
        )
        return status, reached

    def test_missing_key_is_rejected_before_inner_app(self):
        status, reached = self.run_request([])
        self.assertEqual(status, 401)
        self.assertEqual(reached, [])

    def test_wrong_key_is_rejected_before_inner_app(self):
        status, reached = self.run_request([(b"x-api-key", b"wrong")])
        self.assertEqual(status, 401)
        self.assertEqual(reached, [])

    def test_correct_key_reaches_inner_app(self):
        status, reached = self.run_request([(b"x-api-key", b"test-secret")])
        self.assertEqual(status, 204)
        self.assertEqual(reached, [True])

    def test_bearer_token_is_accepted(self):
        status, reached = self.run_request(
            [(b"authorization", b"Bearer test-secret")]
        )
        self.assertEqual(status, 204)
        self.assertEqual(reached, [True])

    def test_missing_server_key_fails_closed(self):
        status, reached = self.run_request([], configured_key="")
        self.assertEqual(status, 503)
        self.assertEqual(reached, [])


if __name__ == "__main__":
    unittest.main()
