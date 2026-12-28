"""Deterministic, low-resource media analysis primitives for smart editing.

This module does not call paid AI services. It extracts scene-change and
silence signals with the bundled FFmpeg executable so a later edit planner
can make explainable, testable cut decisions.
"""
from __future__ import annotations

import re
import subprocess
from typing import Any


class SmartAnalysisError(RuntimeError):
    """Raised when a source clip cannot be analyzed safely."""


_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_SIZE_RE = re.compile(r"\b(\d{2,5})x(\d{2,5})\b")
_SCENE_RE = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")
_SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9]+(?:\.[0-9]+)?)")
_SILENCE_END_RE = re.compile(
    r"silence_end:\s*([0-9]+(?:\.[0-9]+)?).*?silence_duration:\s*([0-9]+(?:\.[0-9]+)?)"
)


def _run(command: list[str], timeout: int) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(command, capture_output=True, text=True,
                              timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SmartAnalysisError("FFmpeg analysis could not be completed.") from exc


def _parse_duration(stderr: str) -> float:
    match = _DURATION_RE.search(stderr or "")
    if not match:
        raise SmartAnalysisError("Could not read source duration.")
    hours, minutes, seconds = match.groups()
    duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    if duration <= 0:
        raise SmartAnalysisError("Source duration is invalid.")
    return duration


def analyze_clip(ffmpeg: str, source_path: str, *,
                 scene_threshold: float = 0.30,
                 silence_noise_db: int = -35,
                 silence_min_duration: float = 0.45,
                 max_duration_seconds: float = 1800) -> dict[str, Any]:
    """Return bounded technical and editorial signals for one local video.

    Scene changes are candidate visual cut points, not guaranteed semantic
    highlights. Silence intervals are advisory and must not be cut blindly.
    """
    if not 0.10 <= float(scene_threshold) <= 0.80:
        raise SmartAnalysisError("Scene threshold must be between 0.10 and 0.80.")
    if not -60 <= int(silence_noise_db) <= -15:
        raise SmartAnalysisError("Silence threshold is outside supported bounds.")
    if not 0.10 <= float(silence_min_duration) <= 5:
        raise SmartAnalysisError("Silence duration is outside supported bounds.")

    probe = _run([ffmpeg, "-hide_banner", "-i", str(source_path)], 45)
    stderr = probe.stderr or ""
    duration = _parse_duration(stderr)
    if duration > float(max_duration_seconds):
        raise SmartAnalysisError("Source clip exceeds the analysis duration limit.")
    size = _SIZE_RE.search(stderr)
    width, height = (int(size.group(1)), int(size.group(2))) if size else (0, 0)

    scene = _run([
        ffmpeg, "-hide_banner", "-i", str(source_path),
        "-vf", f"select='gt(scene,{float(scene_threshold):.2f})',showinfo",
        "-an", "-f", "null", "-",
    ], 180)
    if scene.returncode != 0:
        raise SmartAnalysisError("Visual scene analysis failed.")
    scene_points = sorted({
        round(float(value), 3)
        for value in _SCENE_RE.findall(scene.stderr or "")
        if 0.0 < float(value) < duration
    })

    silence = _run([
        ffmpeg, "-hide_banner", "-i", str(source_path),
        "-vn", "-af",
        f"silencedetect=noise={int(silence_noise_db)}dB:d={float(silence_min_duration):.2f}",
        "-f", "null", "-",
    ], 180)
    # Some valid video files have no audio stream. In that case silence
    # analysis is unavailable rather than a fatal error.
    silence_log = silence.stderr or ""
    starts = [float(value) for value in _SILENCE_START_RE.findall(silence_log)]
    ends = [(float(end), float(length))
            for end, length in _SILENCE_END_RE.findall(silence_log)]
    silence_intervals = []
    for index, start in enumerate(starts):
        if index < len(ends):
            end, length = ends[index]
        else:
            end, length = duration, max(0.0, duration - start)
        end = min(duration, max(start, end))
        if end > start:
            silence_intervals.append({
                "start_seconds": round(start, 3),
                "end_seconds": round(end, 3),
                "duration_seconds": round(length, 3),
            })

    # Candidate cut points are deliberately sparse and capped. They are
    # evidence for an editor, not an automatic instruction to cut at every
    # scene transition.
    return {
        "success": True,
        "duration_seconds": round(duration, 3),
        "width": width,
        "height": height,
        "scene_change_candidates": scene_points[:250],
        "silence_intervals": silence_intervals[:250],
        "signals": {
            "scene_changes_detected": len(scene_points),
            "silence_intervals_detected": len(silence_intervals),
            "audio_analysis_available": silence.returncode == 0,
        },
        "editorial_guidance": [
            "Treat scene changes as candidate boundaries, not semantic highlights.",
            "Do not remove pauses inside dialogue without transcript or context.",
            "Keep source audio unless an approved narration or sound-design plan replaces it.",
            "Use human review for factual, emotional, and continuity-sensitive cuts.",
        ],
    }
