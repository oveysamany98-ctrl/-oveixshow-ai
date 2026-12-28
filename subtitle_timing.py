"""Transcript cue timing helpers for dialogue-safe editorial planning."""
from __future__ import annotations

import re


_TIMESTAMP_TOKEN = r"(?:\d{1,}:)?[0-5]?\d:[0-5]?\d[,.]\d{1,3}"
_TIMESTAMP_LINE = re.compile(
    rf"^\s*({_TIMESTAMP_TOKEN})\s*-->\s*({_TIMESTAMP_TOKEN})(?:\s+.*)?$"
)


def _timestamp_seconds(token: str) -> float:
    if not re.fullmatch(_TIMESTAMP_TOKEN, token.strip()):
        raise SubtitleTimingError("Unsupported subtitle timestamp format.")
    clock, millis = re.split(r"[,.]", token.strip(), maxsplit=1)
    parts = [int(part) for part in clock.split(":")]
    if len(parts) == 2:
        minutes, seconds = parts
        hours = 0
    elif len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        raise SubtitleTimingError("Unsupported subtitle timestamp format.")
    return hours * 3600 + minutes * 60 + seconds + int(millis.ljust(3, "0")) / 1000


def parse_subtitle_timestamps(
    subtitle_text: str,
    duration_seconds: float,
    *,
    max_cues: int = 500,
) -> list[dict[str, float]]:
    """Parse SRT/WebVTT cue timestamps without retaining or interpreting text."""
    if not isinstance(subtitle_text, str) or len(subtitle_text) > 200_000:
        raise SubtitleTimingError("Subtitle text must be a string of at most 200000 characters.")
    duration = float(duration_seconds)
    if duration <= 0 or duration > 1800:
        raise SubtitleTimingError("duration_seconds must be between 0 and 1800.")
    if not isinstance(max_cues, int) or not 1 <= max_cues <= 500:
        raise SubtitleTimingError("max_cues must be between 1 and 500.")

    cues = []
    for line_number, line in enumerate(subtitle_text.lstrip("\ufeff").splitlines(), start=1):
        if "-->" not in line:
            continue
        match = _TIMESTAMP_LINE.fullmatch(line)
        if not match:
            raise SubtitleTimingError(f"Malformed subtitle timing line at line {line_number}.")
        start = _timestamp_seconds(match.group(1))
        end = _timestamp_seconds(match.group(2))
        if not 0 <= start < end <= duration:
            raise SubtitleTimingError(f"Subtitle cue at line {line_number} is outside the source duration.")
        cues.append({"start_seconds": round(start, 3), "end_seconds": round(end, 3)})
        if len(cues) > max_cues:
            raise SubtitleTimingError(f"Subtitle file contains more than {max_cues} cues.")
    if not cues:
        raise SubtitleTimingError("No SRT/WebVTT cue timestamps were found.")
    return cues


class SubtitleTimingError(ValueError):
    """Raised when subtitle cue timing data is invalid."""


def protected_intervals_from_cues(
    cues: list[dict],
    duration_seconds: float,
    *,
    merge_gap_seconds: float = 0.30,
) -> list[dict[str, float]]:
    """Convert timed subtitle cues into merged protected speech intervals.

    Text is intentionally not interpreted: callers supply cue timing from an
    existing SRT/VTT/transcription stage. Nearby cues are merged so cuts do
    not land in short natural pauses inside one spoken thought.
    """
    duration = float(duration_seconds)
    gap = float(merge_gap_seconds)
    if duration <= 0 or duration > 1800:
        raise SubtitleTimingError("duration_seconds must be between 0 and 1800.")
    if not 0 <= gap <= 2:
        raise SubtitleTimingError("merge_gap_seconds must be between 0 and 2.")
    if not isinstance(cues, list) or len(cues) > 500:
        raise SubtitleTimingError("cues must contain at most 500 timed entries.")

    intervals: list[tuple[float, float]] = []
    for cue in cues:
        if not isinstance(cue, dict):
            raise SubtitleTimingError("Each cue must be an object.")
        try:
            start = float(cue["start_seconds"])
            end = float(cue["end_seconds"])
        except (KeyError, TypeError, ValueError):
            raise SubtitleTimingError("Each cue requires numeric start_seconds and end_seconds.")
        if not 0 <= start < end <= duration:
            raise SubtitleTimingError("A subtitle cue is outside the source duration.")
        intervals.append((start, end))

    intervals.sort()
    merged: list[list[float]] = []
    for start, end in intervals:
        if merged and start - merged[-1][1] <= gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [
        {"start_seconds": round(start, 3), "end_seconds": round(end, 3)}
        for start, end in merged
    ]
