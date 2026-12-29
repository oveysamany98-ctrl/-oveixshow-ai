"""Deterministic selection and EDL planning for two daily Shorts.

Candidates must come from long-form videos already produced for the same day.
This module ranks supplied highlight candidates; it does not download, copy,
or infer copyrighted footage and does not claim to perform semantic analysis.
"""
from __future__ import annotations

from typing import Any
import math


class ShortsPlanError(ValueError):
    """Raised when highlight candidates cannot form two safe Shorts."""


MIN_SHORT_SECONDS = 15.0
MAX_SHORT_SECONDS = 60.0


def build_daily_shorts_plans(
    candidates: list[dict[str, Any]],
    source_media_ids: list[int],
    *,
    required_count: int = 2,
    min_seconds: float = MIN_SHORT_SECONDS,
    max_seconds: float = MAX_SHORT_SECONDS,
) -> list[dict[str, Any]]:
    """Return two ranked, distinct vertical EDL plans from daily long videos.

    Each candidate has: candidate_id, source_media_id, start_seconds,
    end_seconds, score, and an optional Persian hook. Source IDs must be in
    source_media_ids, whose order defines EDL clip_index values.
    """
    if required_count != 2:
        raise ShortsPlanError("The daily Shorts policy requires exactly two outputs.")
    if not isinstance(source_media_ids, list) or not source_media_ids:
        raise ShortsPlanError("At least one same-day long-form source video is required.")
    if len(set(source_media_ids)) != len(source_media_ids) or any(
        not isinstance(value, int) or isinstance(value, bool) or value <= 0
        for value in source_media_ids
    ):
        raise ShortsPlanError("Source media IDs must be unique positive integers.")
    if (not math.isfinite(min_seconds) or not math.isfinite(max_seconds)
            or min_seconds <= 0 or max_seconds < min_seconds or max_seconds > 180):
        raise ShortsPlanError("Short duration bounds are invalid.")

    source_index = {media_id: index for index, media_id in enumerate(source_media_ids)}
    valid: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        candidate_id = str(candidate.get("candidate_id") or "").strip()
        media_id = candidate.get("source_media_id")
        if (not candidate_id or candidate_id in seen_ids
                or not isinstance(media_id, int) or isinstance(media_id, bool)
                or media_id not in source_index):
            continue
        try:
            start = float(candidate.get("start_seconds"))
            end = float(candidate.get("end_seconds"))
            score = float(candidate.get("score", 0))
        except (TypeError, ValueError):
            continue
        duration = end - start
        if (
            not all(math.isfinite(value) for value in (start, end, score, duration))
            or start < 0 or duration < min_seconds or duration > max_seconds
            or score < 0 or score > 100
        ):
            continue
        hook = str(candidate.get("hook") or "").strip()
        if len(hook) > 180:
            hook = hook[:177].rstrip() + "..."
        valid.append({
            "candidate_id": candidate_id,
            "source_media_id": media_id,
            "clip_index": source_index[media_id],
            "start_seconds": round(start, 3),
            "end_seconds": round(end, 3),
            "duration_seconds": round(duration, 3),
            "score": score,
            "hook": hook,
        })
        seen_ids.add(candidate_id)

    # Highest score first, stable candidate ID tie-break; reject overlapping
    # moments from the same source so the two Shorts are meaningfully distinct.
    valid.sort(key=lambda item: (-item["score"], item["candidate_id"]))
    selected: list[dict[str, Any]] = []
    for item in valid:
        overlaps = any(
            prior["source_media_id"] == item["source_media_id"]
            and max(prior["start_seconds"], item["start_seconds"])
                < min(prior["end_seconds"], item["end_seconds"])
            for prior in selected
        )
        if not overlaps:
            selected.append(item)
        if len(selected) == required_count:
            break
    if len(selected) != required_count:
        raise ShortsPlanError(
            "Two distinct valid highlight moments from today's long videos are required."
        )

    plans = []
    for number, item in enumerate(selected, start=1):
        plans.append({
            "short_number": number,
            "candidate_id": item["candidate_id"],
            "source_media_id": item["source_media_id"],
            "hook": item["hook"],
            "target_aspect_ratio": "9:16",
            "segments": [{
                "clip_index": item["clip_index"],
                "start_seconds": item["start_seconds"],
                "end_seconds": item["end_seconds"],
                "purpose": "short_highlight",
            }],
            "duration_seconds": item["duration_seconds"],
            "selection_score": item["score"],
        })
    return plans


def parse_manual_shorts_render_command(command_text: str) -> tuple[list[int], list[dict[str, Any]]]:
    """Parse an owner-reviewed Telegram request for exactly two Shorts.

    Supported forms:
      /shortsrender MEDIA_ID START1 END1 START2 END2
      /shortsrender MEDIA_ID1 MEDIA_ID2 START1 END1 START2 END2

    Timecodes must come from the final same-day long-form source videos.
    """
    fields = str(command_text or "").strip().split()
    if fields and fields[0].split("@", 1)[0].lower() == "/shortsrender":
        fields = fields[1:]
    if len(fields) == 5:
        source_ids_raw = [fields[0]]
        timing_raw = fields[1:]
        source_for_candidate = [0, 0]
    elif len(fields) == 6:
        source_ids_raw = fields[:2]
        timing_raw = fields[2:]
        source_for_candidate = [0, 1]
    else:
        raise ShortsPlanError(
            "Use /shortsrender MEDIA_ID START1 END1 START2 END2, or "
            "/shortsrender MEDIA_ID1 MEDIA_ID2 START1 END1 START2 END2."
        )
    try:
        source_ids = [int(value) for value in source_ids_raw]
        timings = [float(value) for value in timing_raw]
    except (TypeError, ValueError) as exc:
        raise ShortsPlanError("Media IDs and timecodes must be valid numbers.") from exc
    if any(value <= 0 for value in source_ids) or len(set(source_ids)) != len(source_ids):
        raise ShortsPlanError("Source media IDs must be positive and unique.")
    if len(timings) != 4 or not all(math.isfinite(value) for value in timings):
        raise ShortsPlanError("All four timecodes must be finite numbers.")
    candidates = []
    for index in range(2):
        start = timings[index * 2]
        end = timings[index * 2 + 1]
        if start < 0 or not MIN_SHORT_SECONDS <= end - start <= MAX_SHORT_SECONDS:
            raise ShortsPlanError("Each Short must be a 15–60 second range with a non-negative start.")
        candidates.append({
            "candidate_id": f"owner-reviewed-{index + 1}",
            "source_media_id": source_ids[source_for_candidate[index]],
            "start_seconds": start,
            "end_seconds": end,
            "score": 100,
            "hook": "",
        })
    # Reuse the planner's overlap and source validation before any queue write.
    build_daily_shorts_plans(candidates, source_ids)
    return source_ids, candidates
