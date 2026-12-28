"""Optional Claude-powered edit-decision planner.

This module only plans cuts from user-provided clip metadata/transcripts. It never
downloads third-party videos and never renders media. The existing FFmpeg worker
remains responsible for rendering. API calls are opt-in and require an explicit
ANTHROPIC_API_KEY and ANTHROPIC_MODEL configuration.
"""
from __future__ import annotations

import json
import os
from typing import Any

import httpx


EDIT_PLAN_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "version": {"type": "string", "enum": ["1.0"]},
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "target_aspect_ratio": {"type": "string", "enum": ["16:9", "9:16"]},
        "segments": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "clip_index": {"type": "integer"},
                    "start_seconds": {"type": "number"},
                    "end_seconds": {"type": "number"},
                    "purpose": {
                        "type": "string",
                        "enum": ["hook", "setup", "payoff", "reaction", "transition", "brand_intro", "outro"],
                    },
                    "on_screen_text": {"type": "string"},
                    "notes": {"type": "string"},
                },
                "required": [
                    "clip_index", "start_seconds", "end_seconds",
                    "purpose", "on_screen_text", "notes",
                ],
            },
        },
    },
    "required": ["version", "title", "summary", "target_aspect_ratio", "segments"],
}


class ClaudeEditorError(RuntimeError):
    """Raised when Claude cannot return a safe, valid edit plan."""


def validate_edit_plan(plan: dict[str, Any], clips: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate model output against actual clip durations and indices."""
    if not isinstance(plan, dict) or plan.get("version") != "1.0":
        raise ClaudeEditorError("Invalid edit-plan version or root object.")
    if plan.get("target_aspect_ratio") not in {"16:9", "9:16"}:
        raise ClaudeEditorError("Unsupported target aspect ratio.")
    segments = plan.get("segments")
    if not isinstance(segments, list) or not segments or len(segments) > 100:
        raise ClaudeEditorError("An edit plan must contain between 1 and 100 segments.")
    checked = []
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise ClaudeEditorError(f"Segment {index + 1} is not an object.")
        clip_index = segment.get("clip_index")
        if not isinstance(clip_index, int) or isinstance(clip_index, bool) or not 0 <= clip_index < len(clips):
            raise ClaudeEditorError(f"Segment {index + 1} refers to an unknown clip.")
        try:
            start = float(segment["start_seconds"])
            end = float(segment["end_seconds"])
            duration = float(clips[clip_index]["duration_seconds"])
        except (KeyError, TypeError, ValueError):
            raise ClaudeEditorError(f"Segment {index + 1} has invalid timing metadata.") from None
        if duration <= 0 or start < 0 or end <= start or end > duration + 0.05:
            raise ClaudeEditorError(f"Segment {index + 1} exceeds the source clip duration.")
        purpose = segment.get("purpose")
        if purpose not in {"hook", "setup", "payoff", "reaction", "transition", "brand_intro", "outro"}:
            raise ClaudeEditorError(f"Segment {index + 1} has an unknown purpose.")
        if purpose == "brand_intro" and abs((end - start) - 8.04) > 0.01:
            raise ClaudeEditorError("The Oveix Show brand_intro segment must be exactly 8.04 seconds.")
        checked.append({
            "clip_index": clip_index,
            "start_seconds": round(start, 3),
            "end_seconds": round(min(end, duration), 3),
            "purpose": purpose,
            "on_screen_text": str(segment.get("on_screen_text") or "")[:120],
            "notes": str(segment.get("notes") or "")[:500],
        })
    return {
        "version": "1.0",
        "title": str(plan.get("title") or "Oveixshow edit")[:120],
        "summary": str(plan.get("summary") or "")[:1200],
        "target_aspect_ratio": plan["target_aspect_ratio"],
        "segments": checked,
    }


async def create_edit_plan(
    clips: list[dict[str, Any]],
    transcript: str,
    target_aspect_ratio: str = "16:9",
    target_duration_seconds: int = 300,
) -> dict[str, Any]:
    """Ask Claude for a structured cut plan; does not incur cost unless called."""
    api_key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    model = (os.environ.get("ANTHROPIC_MODEL") or "").strip()
    if not api_key or not model:
        raise ClaudeEditorError(
            "Claude editor is not configured. ANTHROPIC_API_KEY and ANTHROPIC_MODEL are required."
        )
    if not clips or len(clips) > 40:
        raise ClaudeEditorError("Provide between 1 and 40 user-owned source clips.")
    if target_aspect_ratio not in {"16:9", "9:16"}:
        raise ClaudeEditorError("Target aspect ratio must be 16:9 or 9:16.")
    safe_clips = []
    for index, clip in enumerate(clips):
        duration = float(clip.get("duration_seconds") or 0)
        if duration <= 0:
            raise ClaudeEditorError(f"Clip {index + 1} has no verified duration.")
        safe_clips.append({
            "clip_index": index,
            "file_name": str(clip.get("file_name") or f"clip_{index + 1}")[:120],
            "duration_seconds": duration,
            "width": int(clip.get("width") or 0),
            "height": int(clip.get("height") or 0),
        })
    prompt = {
        "target_aspect_ratio": target_aspect_ratio,
        "target_duration_seconds": max(15, min(int(target_duration_seconds), 1800)),
        "clips": safe_clips,
        "transcript": str(transcript or "")[:60000],
        "instructions": (
            "Create an original, engaging edit plan for Oveixshow using only these user-uploaded clips. "
            "Choose meaningful in/out times within each clip duration. Prefer a strong opening hook, "
            "clear setup/payoff, concise pacing, and coherent transitions. For every long-form video, place the owner-provided Oveix Show logo-motion asset as a separate brand_intro segment lasting exactly 8.040 seconds after Parisa finishes her spoken self-introduction/topic preview and before the main content. Never synthesize or approximate the logo. Only include this segment when that actual asset is among the supplied clips; if absent, do not invent a clip and report the missing asset. Do not invent events or dialogue. "
            "Return only the required JSON schema. This is a cut list, not an instruction to add copyrighted music."
        ),
    }
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2026-10-21",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 5000,
        "system": "You are a professional video editor. Return a precise, conservative edit decision list.",
        "messages": [{"role": "user", "content": json.dumps(prompt, ensure_ascii=False)}],
        "output_config": {"format": {"type": "json_schema", "schema": EDIT_PLAN_SCHEMA}},
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=15.0)) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload,
            )
        response.raise_for_status()
        body = response.json()
        text_blocks = [
            block.get("text", "") for block in body.get("content", [])
            if block.get("type") == "text"
        ]
        if not text_blocks:
            raise ClaudeEditorError("Claude returned no edit-plan content.")
        raw_plan = json.loads("\n".join(text_blocks))
        return validate_edit_plan(raw_plan, safe_clips)
    except ClaudeEditorError:
        raise
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise ClaudeEditorError(
            f"Claude edit planning failed ({type(exc).__name__})."
        ) from None
