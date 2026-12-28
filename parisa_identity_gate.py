"""Pure selection helpers for fail-closed Parisa visible-shot identity checks."""
from __future__ import annotations

VISIBLE_PARISA_PURPOSES = {"parisa_on_screen_intro", "parisa_on_screen_outro", "parisa_on_screen"}


def visible_parisa_media_ids(media_ids: list[int], edit_plan: dict) -> list[int]:
    """Resolve visible Parisa EDL segments to distinct source media IDs."""
    if not isinstance(media_ids, list) or not isinstance(edit_plan, dict):
        raise ValueError("Media IDs and edit plan must be valid collections.")
    segments = edit_plan.get("segments")
    if not isinstance(segments, list):
        raise ValueError("Edit plan segments are missing.")
    selected = []
    for segment in segments:
        if not isinstance(segment, dict):
            continue
        if segment.get("purpose") not in VISIBLE_PARISA_PURPOSES:
            continue
        index = segment.get("clip_index")
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(media_ids):
            raise ValueError("Visible Parisa segment references an invalid source clip.")
        media_id = media_ids[index]
        if isinstance(media_id, bool) or not isinstance(media_id, int) or media_id <= 0:
            raise ValueError("Visible Parisa segment source media ID is invalid.")
        if media_id not in selected:
            selected.append(media_id)
    return selected
