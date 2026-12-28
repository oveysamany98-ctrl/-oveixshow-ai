"""Safe filename-based matching for optional subtitle sidecars."""
from __future__ import annotations

from pathlib import Path
from typing import Any


SUBTITLE_SUFFIXES = {".srt", ".vtt"}


def match_subtitle_sidecars(
    clip_file_names: list[str],
    subtitle_assets: list[dict[str, Any]],
) -> list[int | None]:
    """Match at most one newest SRT/VTT asset to each clip by exact file stem.

    The caller must provide only assets already scoped to the same owner/chat.
    No fuzzy matching is used: ambiguous or unrelated names are never guessed.
    """
    by_stem: dict[str, int] = {}
    # The query supplies newest-first rows, so the first exact stem wins.
    for asset in subtitle_assets:
        name = str(asset.get("file_name") or "")
        suffix = Path(name).suffix.lower()
        if suffix not in SUBTITLE_SUFFIXES:
            continue
        try:
            media_id = int(asset["id"])
        except (KeyError, TypeError, ValueError):
            continue
        if media_id <= 0:
            continue
        stem = Path(name).stem.strip().casefold()
        if stem and stem not in by_stem:
            by_stem[stem] = media_id

    matches: list[int | None] = []
    for clip_name in clip_file_names:
        stem = Path(str(clip_name or "")).stem.strip().casefold()
        matches.append(by_stem.get(stem))
    return matches
