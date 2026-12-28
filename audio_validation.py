"""Audio timeline validation for the Parisa/logo opening."""
from __future__ import annotations

import math
import re


PARISA_PURPOSES = {"parisa_on_screen_intro", "parisa_voice_intro"}
AUDIO_BEARING_PRESENTER_PURPOSES = PARISA_PURPOSES | {
    "brand_intro", "parisa_on_screen_outro"
}


def required_narration_silence_intervals(edit_plan: dict) -> list[dict[str, float]]:
    """Return timeline intervals where original presenter/logo audio must not be duplicated."""
    if not isinstance(edit_plan, dict) or not isinstance(edit_plan.get("segments"), list):
        return []
    cursor = 0.0
    intervals: list[dict[str, float]] = []
    for segment in edit_plan["segments"]:
        if not isinstance(segment, dict):
            raise ValueError("The edit plan contains an invalid segment.")
        try:
            start = float(segment.get("start_seconds", 0))
            end = float(segment.get("end_seconds", 0))
        except (TypeError, ValueError):
            raise ValueError("The edit plan contains invalid audio timing.")
        duration = end - start
        if not math.isfinite(cursor) or not math.isfinite(duration) or duration <= 0:
            raise ValueError("The edit plan contains invalid audio timing.")
        if segment.get("purpose") in AUDIO_BEARING_PRESENTER_PURPOSES:
            interval = {"start_seconds": round(cursor, 3), "end_seconds": round(cursor + duration, 3)}
            if intervals and abs(intervals[-1]["end_seconds"] - interval["start_seconds"]) <= 0.01:
                intervals[-1]["end_seconds"] = interval["end_seconds"]
            else:
                intervals.append(interval)
        cursor += duration
    if sum(item["end_seconds"] - item["start_seconds"] for item in intervals) > 120:
        raise ValueError("Presenter/logo source-audio intervals cannot exceed 120 seconds in total.")
    return intervals


def narration_has_required_silence_intervals(
    ffmpeg_stderr: str, intervals: list[dict[str, float]], audio_duration_seconds: float,
    *, tolerance_seconds: float = 0.15,
) -> bool:
    """Check silencedetect output covers each required interval, including silence to EOF."""
    try:
        audio_duration = float(audio_duration_seconds)
        tolerance = float(tolerance_seconds)
    except (TypeError, ValueError):
        return False
    if not math.isfinite(audio_duration) or audio_duration <= 0 or not math.isfinite(tolerance) or tolerance < 0:
        return False
    starts = [float(v) for v in re.findall(r"silence_start:\s*(-?\d+(?:\.\d+)?)", ffmpeg_stderr or "")]
    ends = [float(v) for v in re.findall(r"silence_end:\s*(-?\d+(?:\.\d+)?)", ffmpeg_stderr or "")]
    detected = []
    for index, start in enumerate(starts):
        end = ends[index] if index < len(ends) else audio_duration
        if end > start:
            detected.append((start, min(end, audio_duration)))
    for interval in intervals or []:
        try:
            start, end = float(interval["start_seconds"]), float(interval["end_seconds"])
        except (KeyError, TypeError, ValueError):
            return False
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start or end > audio_duration + tolerance:
            return False
        if not any(a <= start + tolerance and b >= end - tolerance for a, b in detected):
            return False
    return True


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
