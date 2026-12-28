"""Audio timeline validation for the Parisa/logo opening."""
from __future__ import annotations

import math
import re


PARISA_PURPOSES = {"parisa_on_screen_intro", "parisa_voice_intro"}


def required_opening_silence_seconds(edit_plan: dict) -> float:
    """Return the duration that narration must leave silent before main content."""
    if not isinstance(edit_plan, dict):
        return 0.0
    segments = edit_plan.get("segments")
    if not isinstance(segments, list) or not segments:
        return 0.0
    first = segments[0]
    if not isinstance(first, dict) or first.get("purpose") not in PARISA_PURPOSES:
        return 0.0
    if len(segments) < 2 or not isinstance(segments[1], dict) or segments[1].get("purpose") != "brand_intro":
        raise ValueError("A Parisa introduction must be followed by the approved logo-motion segment.")
    total = 0.0
    for segment in segments[:2]:
        try:
            start = float(segment.get("start_seconds", 0))
            end = float(segment.get("end_seconds", 0))
        except (TypeError, ValueError):
            raise ValueError("The Parisa/logo opening contains invalid timing.")
        duration = end - start
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("The Parisa/logo opening contains invalid timing.")
        total += duration
    if total > 60:
        raise ValueError("The Parisa/logo opening cannot exceed 60 seconds.")
    return round(total, 3)


def narration_has_required_opening_silence(
    ffmpeg_stderr: str,
    required_seconds: float,
    *,
    start_tolerance_seconds: float = 0.05,
    end_tolerance_seconds: float = 0.15,
) -> bool:
    """Check FFmpeg silencedetect output for silence beginning at t=0."""
    required = float(required_seconds)
    if not math.isfinite(required) or not 0 <= required <= 60:
        raise ValueError("required_seconds must be between 0 and 60.")
    if required == 0:
        return True
    output = ffmpeg_stderr or ""
    starts = re.findall(r"silence_start:\s*(-?\d+(?:\.\d+)?)", output)
    ends = re.findall(r"silence_end:\s*(-?\d+(?:\.\d+)?)", output)
    if not starts or not ends:
        return False
    first_start = float(starts[0])
    first_end = float(ends[0])
    return (
        first_start <= start_tolerance_seconds
        and first_end >= required - end_tolerance_seconds
    )
