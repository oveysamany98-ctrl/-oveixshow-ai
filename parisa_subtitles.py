"""Build Persian SRT captions from the exact sentence audio chunks synthesized by Parisa TTS."""
from __future__ import annotations

import math
import re
from typing import Iterable


def _timestamp(seconds: float) -> str:
    # Floor to milliseconds so a cue never rounds past the exact WAV duration.
    total_ms = max(0, int(math.floor(seconds * 1000 + 1e-9)))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _wrap_caption(text: str, width: int = 42) -> str:
    words = re.sub(r"\s+", " ", str(text or "")).strip().split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        if not word:
            continue
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return "\n".join(lines)


def build_parisa_srt(
    intro_chunks: Iterable[dict],
    main_chunks: Iterable[dict],
    intro_duration_seconds: float,
    logo_duration_seconds: float,
    audio_duration_seconds: float,
) -> str:
    """Create sentence-level captions aligned to actual synthesized chunk durations.

    The logo interval is intentionally left without speech captions. Chunk gaps
    are preserved exactly as emitted by tiny-ava, so cue boundaries do not drift.
    """
    intro_duration = float(intro_duration_seconds)
    logo_duration = float(logo_duration_seconds)
    audio_duration = float(audio_duration_seconds)
    if not all(math.isfinite(x) for x in (intro_duration, logo_duration, audio_duration)):
        raise ValueError("Subtitle timeline values must be finite.")
    if intro_duration <= 0 or logo_duration < 0 or audio_duration <= intro_duration + logo_duration:
        raise ValueError("Subtitle timeline has invalid intro, logo, or audio duration.")

    cues: list[tuple[float, float, str]] = []

    def append_chunks(chunks: Iterable[dict], cursor: float, limit: float) -> float:
        for item in chunks:
            if not isinstance(item, dict):
                raise ValueError("TTS caption chunk must be an object.")
            caption = _wrap_caption(item.get("text", ""))
            duration = float(item.get("duration_seconds", 0))
            gap = float(item.get("gap_after_seconds", 0))
            if not caption or not math.isfinite(duration) or not math.isfinite(gap) or duration <= 0 or gap < 0:
                raise ValueError("TTS caption chunk has invalid text or timing.")
            end = cursor + duration
            if end > limit + 0.025:
                raise ValueError("Caption timing exceeds its narration section.")
            cues.append((cursor, min(end, limit), caption))
            cursor = end + gap
        return cursor

    intro_end = append_chunks(intro_chunks, 0.0, intro_duration)
    if intro_end > intro_duration + 0.025:
        raise ValueError("Intro caption chunks exceed the selected Parisa intro clip.")
    main_start = intro_duration + logo_duration
    append_chunks(main_chunks, main_start, audio_duration)
    if not cues:
        raise ValueError("No Persian caption cues were generated.")

    blocks = []
    previous_end = -1.0
    for index, (start, end, caption) in enumerate(cues, 1):
        if start < previous_end - 0.001 or end <= start:
            raise ValueError("Generated subtitle cues overlap or have invalid duration.")
        blocks.append(f"{index}\n{_timestamp(start)} --> {_timestamp(end)}\n{caption}")
        previous_end = end
    return "\n\n".join(blocks) + "\n"
