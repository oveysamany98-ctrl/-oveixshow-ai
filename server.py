
import os
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

BASE_DIR = Path(__file__).resolve().parent

mcp = FastMCP("Oveixshow Master Manager")

AGENTS = {
    "researcher": "Research & Script Agent",
    "video_producer": "Video Production Agent",
    "seo_thumbnail": "SEO & Thumbnail Agent",
}

DAILY_LIMITS = {
    "long_videos": 2,
    "shorts": 1,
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
        "execution_status": "Initial MCP server; agents are not yet connected.",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@mcp.tool()
def get_agent_instructions(agent: str) -> str:
    """Read instructions for one of the three production agents."""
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
    """Read the Master Manager instructions."""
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
        return {"success": False, "message": "A topic is required."}

    return {
        "success": False,
        "status": "not_started",
        "topic": topic,
        "message": "Production engine is not connected. No video was generated.",
    }


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
    )
