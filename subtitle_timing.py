"""Transcript cue timing helpers for dialogue-safe editorial planning."""
from __future__ import annotations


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
