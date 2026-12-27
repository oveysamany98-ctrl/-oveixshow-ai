
import os
import hmac
from datetime import datetime, timezone
from pathlib import Path

import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP

BASE_DIR = Path(__file__).resolve().parent

mcp = FastMCP(
    "Oveixshow Master Manager",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "10000")),
)

AGENTS = {
    "researcher": "Research & Script Agent",
    "video_producer": "Video Production Agent",
    "seo_thumbnail": "SEO & Thumbnail Agent",
}

DAILY_LIMITS = {
    "long_videos": {"minimum": 2, "maximum": 3},
    "shorts": {"minimum": 2, "maximum": 2},
    "shorts_source": "Selected highlights from daily long videos",
}


def read_agent_file(filename):
    path = BASE_DIR / "agents" / filename
    if not path.exists():
        return "Instruction file not found."
    return path.read_text(encoding="utf-8")


@mcp.tool()
def system_status() -> dict:
    """Show the current Oveixshow system status."""
    return {
        "system": "Oveixshow AI",
        "manager": "online",
        "agents": AGENTS,
        "daily_limits": DAILY_LIMITS,
        "execution_status": "Gemini connection test available; production engine not connected.",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@mcp.tool()
def get_agent_instructions(agent: str) -> str:
    """Read instructions for one production agent."""
    files = {
        "researcher": "researcher.md",
        "video_producer": "video_producer.md",
        "seo_thumbnail": "seo_thumbnail.md",
    }

    if agent not in files:
        return "Unknown agent. Choose researcher, video_producer, or seo_thumbnail."

    return read_agent_file(files[agent])


@mcp.tool()
def get_manager_instructions() -> str:
    """Read Master Manager instructions."""
    return read_agent_file("manager.md")


@mcp.tool()
def production_report() -> dict:
    """Return the current production report."""
    return {
        "completed_long_videos": 0,
        "completed_shorts": 0,
        "active_tasks": 0,
        "failed_tasks": 0,
        "note": "No production engine is connected yet.",
    }


@mcp.tool()
def start_production(topic: str) -> dict:
    """Register a production request for later execution."""
    topic = topic.strip()

    if not topic:
        return {
            "success": False,
            "message": "A topic is required.",
        }

    return {
        "success": False,
        "status": "not_started",
        "topic": topic,
        "message": "Production engine is not connected. No video was generated.",
    }


@mcp.tool()
async def test_gemini_connection() -> dict:
    """Send one tiny test request to Gemini. Does not start video production."""
    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        return {
            "success": False,
            "status": "missing_key",
            "message": "GEMINI_API_KEY is not configured on the server.",
        }

    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

    url = "https://generativelanguage.googleapis.com/v1beta/interactions"

    payload = {
        "model": model,
        "input": "Reply with exactly: OVEIXSHOW_OK",
        "store": False,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                url,
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )

        if response.status_code == 429:
            return {
                "success": False,
                "status": "quota_or_rate_limit",
                "message": "Gemini free quota or rate limit reached. No paid fallback was attempted.",
            }

        if response.status_code in (401, 403):
            return {
                "success": False,
                "status": "authentication_or_access_error",
                "http_status": response.status_code,
                "message": "Gemini rejected the key or this project does not have access.",
            }

        if response.status_code >= 400:
            try:
                error_data = response.json()
            except ValueError:
                error_data = {
                    "message": response.text[:1000]
                }

            return {
                "success": False,
                "status": "api_error",
                "http_status": response.status_code,
                "model": model,
                "google_error": error_data,
                "message": "Gemini API returned an error. No paid fallback was attempted.",
            }

        data = response.json()
        output_text = ""

        for step in data.get("steps", []):
            for item in step.get("content", []):
                if item.get("type") == "text":
                    output_text += item.get("text", "")

        return {
            "success": True,
            "status": "connected",
            "model": data.get("model", model),
            "response": output_text[:200],
            "message": "Gemini connection test completed. No video production was started.",
        }

    except httpx.TimeoutException:
        return {
            "success": False,
            "status": "timeout",
            "message": "Gemini did not respond within 60 seconds.",
        }

    except httpx.RequestError:
        return {
            "success": False,
            "status": "connection_error",
            "message": "Could not connect to Gemini. Check server network access.",
        }

    except Exception:
        return {
            "success": False,
            "status": "unexpected_error",
            "message": "An unexpected error occurred during the connection test.",
        }


def protect_with_api_key(application):
    async def secured_app(scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope.get("headers", []))
            expected_key = os.environ.get("MCP_API_KEY")

            if not expected_key:
                status = 503
                message = b'{"error":"Server authentication is not configured"}'
            else:
                supplied = headers.get(
                    b"authorization", b""
                ).decode("latin-1")

                expected = f"Bearer {expected_key}"

                if hmac.compare_digest(supplied, expected):
                    await application(scope, receive, send)
                    return

                status = 401
                message = b'{"error":"Unauthorized"}'

            await send({
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json")
                ],
            })

            await send({
                "type": "http.response.body",
                "body": message,
            })
            return

        await application(scope, receive, send)

    return secured_app


app = protect_with_api_key(mcp.streamable_http_app())


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
    )
