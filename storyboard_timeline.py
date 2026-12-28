"""Deterministic storyboard timeline parsing and exact clip-to-scene alignment.

This module does not infer story meaning. It validates explicit scene IDs and
timecodes, flags structural/redundancy risks, and only reorders clips when every
storyboard scene has one unambiguous exact filename match.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any


_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_SCENE_HEADER = re.compile(
    r"^\s{0,3}(?:#{1,6}\s*)?(?:scene|صحنه)\s*[-_:#]?\s*"
    r"([A-Za-z0-9][A-Za-z0-9_.-]{0,31}|[0-9]+)\b(.*)$",
    re.IGNORECASE,
)
_TIME = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"
_TIME_RANGE = re.compile(
    rf"(?P<start>{_TIME})\s*(?:-->|→|–|—|-|to)\s*(?P<end>{_TIME})",
    re.IGNORECASE,
)
_WORDS = re.compile(r"[a-z0-9\u0600-\u06ff]{2,}", re.IGNORECASE)


class StoryboardTimelineError(ValueError):
    """Raised when storyboard timeline data is malformed or ambiguous."""


def _time_seconds(value: str) -> float:
    value = value.translate(_PERSIAN_DIGITS).replace(",", ".")
    parts = value.split(":")
    if len(parts) == 2:
        minutes, seconds = parts
        hours = 0
    elif len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        raise StoryboardTimelineError("Unsupported storyboard timecode.")
    result = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    if result < 0 or result > 7200:
        raise StoryboardTimelineError("Storyboard timecode is outside the two-hour limit.")
    return result


def _normal_id(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.translate(_PERSIAN_DIGITS).casefold())


def _scene_body_tokens(body: str) -> set[str]:
    cleaned = _TIME_RANGE.sub(" ", body.translate(_PERSIAN_DIGITS))
    tokens = set(_WORDS.findall(cleaned.casefold()))
    ignored = {
        "scene", "صحنه", "نریشن", "دیالوگ", "زمان", "مدت", "دوربین",
        "transition", "sound", "design", "continuity", "notes",
    }
    return tokens - ignored


def parse_storyboard_timeline(storyboard_text: str) -> dict[str, Any]:
    """Parse explicit Scene/صحنه headings and time ranges from storyboard text."""
    if not isinstance(storyboard_text, str) or not storyboard_text.strip():
        raise StoryboardTimelineError("Storyboard text is required.")
    if len(storyboard_text) > 120000:
        raise StoryboardTimelineError("Storyboard text exceeds 120000 characters.")

    normalized = storyboard_text.translate(_PERSIAN_DIGITS)
    lines = normalized.splitlines()
    headers: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        match = _SCENE_HEADER.match(line)
        if match:
            headers.append((index, match.group(1).strip(), line))

    if not headers:
        raise StoryboardTimelineError("No explicit Scene/صحنه headings were found.")
    if len(headers) > 200:
        raise StoryboardTimelineError("Storyboard contains more than 200 scenes.")

    scenes: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for position, (line_index, scene_id, heading) in enumerate(headers):
        normalized_id = _normal_id(scene_id)
        if not normalized_id or normalized_id in seen_ids:
            raise StoryboardTimelineError(f"Duplicate or invalid scene ID: {scene_id}.")
        seen_ids.add(normalized_id)
        body_end = headers[position + 1][0] if position + 1 < len(headers) else len(lines)
        body_lines = lines[line_index:body_end]
        time_match = None
        for candidate in body_lines[:6]:
            time_match = _TIME_RANGE.search(candidate)
            if time_match:
                break
        if not time_match:
            raise StoryboardTimelineError(
                f"Scene {scene_id} is missing an explicit start/end timecode in its heading or first five lines."
            )
        start = _time_seconds(time_match.group("start"))
        end = _time_seconds(time_match.group("end"))
        if end <= start:
            raise StoryboardTimelineError(f"Scene {scene_id} has a non-positive time range.")
        scenes.append({
            "scene_id": scene_id,
            "normalized_scene_id": normalized_id,
            "start_seconds": round(start, 3),
            "end_seconds": round(end, 3),
            "duration_seconds": round(end - start, 3),
            "heading": heading.strip()[:240],
            "body": "\n".join(body_lines)[:12000],
        })

    scenes.sort(key=lambda item: (item["start_seconds"], item["end_seconds"]))
    warnings: list[dict[str, Any]] = []
    for index, scene in enumerate(scenes):
        if index == 0:
            continue
        previous = scenes[index - 1]
        delta = scene["start_seconds"] - previous["end_seconds"]
        if delta < -0.05:
            warnings.append({
                "type": "timeline_overlap",
                "scene_ids": [previous["scene_id"], scene["scene_id"]],
                "seconds": round(abs(delta), 3),
            })
        elif delta > 0.25:
            warnings.append({
                "type": "timeline_gap",
                "scene_ids": [previous["scene_id"], scene["scene_id"]],
                "seconds": round(delta, 3),
            })

    duplicate_pairs = []
    token_sets = [_scene_body_tokens(scene["body"]) for scene in scenes]
    for left in range(len(scenes)):
        if len(token_sets[left]) < 8:
            continue
        for right in range(left + 1, len(scenes)):
            if len(token_sets[right]) < 8:
                continue
            union = token_sets[left] | token_sets[right]
            jaccard = len(token_sets[left] & token_sets[right]) / len(union) if union else 0.0
            sequence = SequenceMatcher(
                None,
                " ".join(sorted(token_sets[left])),
                " ".join(sorted(token_sets[right])),
            ).ratio()
            similarity = max(jaccard, sequence)
            if similarity >= 0.88:
                duplicate_pairs.append({
                    "scene_ids": [scenes[left]["scene_id"], scenes[right]["scene_id"]],
                    "similarity": round(similarity, 3),
                })
    for pair in duplicate_pairs:
        warnings.append({"type": "possible_redundant_scene", **pair})

    return {
        "scene_count": len(scenes),
        "timeline_start_seconds": scenes[0]["start_seconds"],
        "timeline_end_seconds": max(scene["end_seconds"] for scene in scenes),
        "scenes": scenes,
        "warnings": warnings,
        "duplicate_scene_pairs": duplicate_pairs,
    }


def _filename_matches_scene(file_name: str, normalized_scene_id: str) -> bool:
    stem = _normal_id(Path(str(file_name or "")).stem)
    if not stem:
        return False
    if stem == normalized_scene_id:
        return True
    # Permit conventional scene_01 / scene-01 / صحنه-۰۱ file prefixes.
    return stem.endswith("scene" + normalized_scene_id) or stem.endswith("صحنه" + normalized_scene_id)


def align_storyboard_clips(
    timeline: dict[str, Any],
    media_files: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return exact scene/file matches; only authorize ordering for a full bijection."""
    if not isinstance(media_files, list) or not media_files:
        raise StoryboardTimelineError("At least one media file is required for alignment.")
    scenes = timeline.get("scenes") or []
    if len(media_files) > 40:
        raise StoryboardTimelineError("At most 40 media files can be aligned.")
    matches: dict[str, int] = {}
    used_media_ids: set[int] = set()
    unmatched_scenes: list[str] = []
    ambiguous_scenes: list[str] = []
    for scene in scenes:
        scene_id = str(scene["scene_id"])
        normalized_id = str(scene["normalized_scene_id"])
        candidates = [
            item for item in media_files
            if _filename_matches_scene(str(item.get("file_name") or ""), normalized_id)
        ]
        if not candidates:
            unmatched_scenes.append(scene_id)
            continue
        if len(candidates) != 1:
            ambiguous_scenes.append(scene_id)
            continue
        media_id = int(candidates[0]["media_id"])
        if media_id in used_media_ids:
            ambiguous_scenes.append(scene_id)
            continue
        used_media_ids.add(media_id)
        matches[scene_id] = media_id

    extra_media_ids = [
        int(item["media_id"]) for item in media_files
        if int(item["media_id"]) not in used_media_ids
    ]
    exact = (
        not unmatched_scenes
        and not ambiguous_scenes
        and len(matches) == len(scenes) == len(media_files)
    )
    ordered_media_ids = [
        matches[scene["scene_id"]] for scene in scenes
    ] if exact else []
    return {
        "exact_match": exact,
        "auto_ordered": exact,
        "ordered_media_ids": ordered_media_ids,
        "matched_scene_count": len(matches),
        "scene_count": len(scenes),
        "unmatched_scene_ids": unmatched_scenes,
        "ambiguous_scene_ids": ambiguous_scenes,
        "unmatched_media_ids": extra_media_ids,
        "note": (
            "All storyboard scenes matched one-to-one by exact filename stem; scene order follows storyboard timecodes."
            if exact else
            "No automatic reordering was applied. Rename clips to exact scene IDs or review the mapping; fuzzy matches are never guessed."
        ),
    }
