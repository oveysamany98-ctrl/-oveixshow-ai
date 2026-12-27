
import asyncio
import hmac
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP


BASE_DIR = Path(__file__).resolve().parent

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
DEFAULT_MODEL = "gemini-3.5-flash-lite"

try:
    LOCAL_TZ = ZoneInfo("Europe/Istanbul")
except ZoneInfoNotFoundError:
    LOCAL_TZ = timezone(timedelta(hours=3))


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

# In-memory counters reset whenever the server restarts or spins down.
MAX_SCRIPTS_PER_DAY = DAILY_LIMITS["long_videos"]["maximum"]
MAX_REQUESTS_PER_DAY = 25

usage = {"date": "", "requests": 0, "scripts": 0}
research_busy = False


def refresh_usage():
    today = datetime.now(LOCAL_TZ).date().isoformat()

    if usage["date"] != today:
        usage.update(date=today, requests=0, scripts=0)


def get_settings():
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    model = (os.environ.get("GEMINI_MODEL") or "").strip() or DEFAULT_MODEL
    return api_key, model


def read_agent_file(filename):
    path = BASE_DIR / "agents" / filename

    if not path.exists():
        return "Instruction file not found."

    return path.read_text(encoding="utf-8")


def failure(status, message, **extra):
    return {
        "success": False,
        "status": status,
        "message": message,
        **extra,
    }


async def call_gemini(payload, api_key, budget, retry_503=False):
    """Return (data, None) or (None, error_dict)."""

    attempts = 2 if retry_503 else 1
    loop = asyncio.get_running_loop()
    deadline = loop.time() + budget
    response = None

    try:
        async with httpx.AsyncClient(timeout=budget) as client:
            for attempt in range(attempts):
                refresh_usage()

                if usage["requests"] >= MAX_REQUESTS_PER_DAY:
                    if response is None:
                        return None, failure(
                            "daily_limit",
                            "Daily Gemini request limit reached.",
                        )
                    break

                usage["requests"] += 1

                response = await asyncio.wait_for(
                    client.post(
                        GEMINI_URL,
                        headers={"x-goog-api-key": api_key},
                        json=payload,
                    ),
                    timeout=max(deadline - loop.time(), 0),
                )

                if (
                    response.status_code == 503
                    and attempt + 1 < attempts
                    and deadline - loop.time() > 40
                ):
                    await asyncio.sleep(10)
                    continue

                break

        if response.status_code >= 400:
            if response.status_code == 429:
                status = "quota_or_rate_limit"
            elif response.status_code in (401, 403):
                status = "authentication_or_access_error"
            else:
                status = "api_error"

            return None, failure(
                status,
                "Gemini API returned an error. No paid fallback was attempted.",
                http_status=response.status_code,
                model=payload["model"],
                google_error=response.text.replace(
                    api_key, "[hidden]"
                )[:1000],
            )

        return response.json(), None

    except (asyncio.TimeoutError, httpx.TimeoutException):
        return None, failure(
            "timeout",
            f"Gemini did not finish within {int(budget)} seconds. "
            "Timeouts are not retried.",
        )

    except httpx.RequestError:
        return None, failure(
            "connection_error",
            "Could not connect to Gemini.",
        )

    except ValueError:
        return None, failure(
            "invalid_response",
            "Gemini returned an unreadable response.",
        )


def extract_text(data):
    return "".join(
        item.get("text", "")
        for step in data.get("steps", [])
        if step.get("type") == "model_output"
        for item in step.get("content", [])
        if item.get("type") == "text"
    )


@mcp.tool()
def system_status() -> dict:
    """Show the current Oveixshow system status."""

    refresh_usage()

    return {
        "system": "Oveixshow AI",
        "manager": "online",
        "agents": AGENTS,
        "daily_limits": DAILY_LIMITS,
        "researcher_usage_today": dict(usage),
        "execution_status": (
            "Researcher available; video and SEO agents not connected."
        ),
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
        return (
            "Unknown agent. Choose researcher, video_producer, "
            "or seo_thumbnail."
        )

    return read_agent_file(files[agent])


@mcp.tool()
def get_manager_instructions() -> str:
    """Read Master Manager instructions."""

    return read_agent_file("manager.md")


@mcp.tool()
def production_report() -> dict:
    """Return the current production report."""

    refresh_usage()

    return {
        "scripts_generated_today": usage["scripts"],
        "completed_long_videos": 0,
        "completed_shorts": 0,
        "active_tasks": 1 if research_busy else 0,
        "failed_tasks": 0,
        "note": (
            "Only the researcher is connected. "
            "Counters reset on restart; failures are not tracked."
        ),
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
        "message": (
            "Production engine is not connected. "
            "No video was generated."
        ),
    }


@mcp.tool()
async def researcher(topic: str) -> dict:
    """Write a Persian 10-15 minute video script and storyboard."""

    global research_busy

    topic = topic.strip()

    if not topic or len(topic) > 500:
        return failure(
            "invalid_topic",
            "Give a topic of 1 to 500 characters.",
        )

    api_key, model = get_settings()

    if not api_key:
        return failure(
            "missing_key",
            "GEMINI_API_KEY is not configured on the server.",
        )

    instructions = read_agent_file("researcher.md")

    if instructions == "Instruction file not found.":
        return failure(
            "missing_instructions",
            "agents/researcher.md was not found.",
        )

    if research_busy:
        return failure(
            "busy",
            "A script is already being generated. Try again later.",
        )

    research_busy = True

    try:
        refresh_usage()

        if usage["scripts"] >= MAX_SCRIPTS_PER_DAY:
            return failure(
                "daily_limit",
                "Daily script limit reached.",
            )

        prompt = (
            f"موضوع ویدیو: {topic}\n\n"
            "به فارسی روان بنویس:\n"
            "۱. عنوان پیشنهادی\n"
            "۲. متن کامل نریشن برای ۱۰ تا ۱۵ دقیقه "
            "(حدود ۱۵۰۰ تا ۲۰۰۰ کلمه)\n"
            "۳. استوری‌بورد صحنه‌به‌صحنه: زمان تقریبی، "
            "تصویر پیشنهادی و پرامپت انگلیسی تصویر\n"
            "۴. یک بخش مناسب برای Short\n"
            "۵. فهرست ادعاهایی که باید با منبع معتبر بررسی شوند\n"
            "دسترسی به جستجو نداری؛ منبع، آمار یا نقل‌قول نساز. "
            "هیچ تصویر یا ویدیویی تولید نکن."
        )

        payload = {
            "model": model,
            "system_instruction": instructions,
            "input": prompt,
            "store": False,
        }

        data, error = await call_gemini(
            payload,
            api_key,
            180.0,
            retry_503=True,
        )

        if error:
            return error

        script = extract_text(data)

        if not script:
            return failure(
                "empty_response",
                "Gemini returned no text.",
            )

        usage["scripts"] += 1

        return {
            "success": True,
            "status": data.get("status", "completed"),
            "topic": topic,
            "model": data.get("model", model),
            "word_count": len(script.split()),
            "script": script,
            "message": (
                "Script only. Facts are not verified. "
                "No image or video was generated."
            ),
        }

    finally:
        research_busy = False


@mcp.tool()
async def test_gemini_connection() -> dict:
    """Send one tiny test request to Gemini."""

    api_key, model = get_settings()

    if not api_key:
        return failure(
            "missing_key",
            "GEMINI_API_KEY is not configured on the server.",
        )

    payload = {
        "model": model,
        "input": "Reply with exactly: OVEIXSHOW_OK",
        "store": False,
    }

    data, error = await call_gemini(
        payload,
        api_key,
        60.0,
    )

    if error:
        return error

    return {
        "success": True,
        "status": "connected",
        "model": data.get("model", model),
        "response": extract_text(data)[:200],
        "message": (
            "Gemini connection test completed. "
            "No video production was started."
        ),
    }


def protect_with_api_key(application):

    async def secured_app(scope, receive, send):

        if scope["type"] == "http":
            headers = dict(scope.get("headers", []))
            expected_key = os.environ.get("MCP_API_KEY")

            if not expected_key:
                status = 503
                message = (
                    b'{"error":"Server authentication is not configured"}'
                )

            else:
                supplied = headers.get(
                    b"authorization",
                    b"",
                )

                expected = f"Bearer {expected_key}".encode()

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
