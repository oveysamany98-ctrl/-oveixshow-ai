"""Pure helpers for constructing safe long-form edit plans."""
from __future__ import annotations

import math
from typing import Any


BRAND_INTRO_DURATION_SECONDS = 8.04
PARISA_INTRO_PURPOSES = {"parisa_on_screen_intro", "parisa_voice_intro"}


class EditPlanBuildError(ValueError):
    """Raised when a long-form edit plan cannot satisfy the brand-opening rules."""


def add_parisa_intro_and_brand_motion(
    edit_plan: dict[str, Any],
    media_ids: list[int],
    analyzed_clips: list[dict[str, Any]],
    intro_media_id: int,
    intro_mode: str,
) -> dict[str, Any]:
    """Return a copy of an EDL with the dedicated Parisa intro and logo inserted.

    The selected intro clip is removed from ordinary main-content segments and
    placed first. The approved 8.04-second logo segment follows immediately.
    """
    if not isinstance(edit_plan, dict) or not isinstance(edit_plan.get("segments"), list):
        raise EditPlanBuildError("A valid draft edit plan is required.")
    if edit_plan.get("target_aspect_ratio") != "16:9":
        raise EditPlanBuildError("Parisa's branded opening is only valid for 16:9 long-form video.")
    if intro_mode not in PARISA_INTRO_PURPOSES:
        raise EditPlanBuildError("Choose either an on-screen Parisa intro or a Parisa voice intro.")
    if not isinstance(media_ids, list) or not isinstance(analyzed_clips, list) or len(media_ids) != len(analyzed_clips):
        raise EditPlanBuildError("Analyzed clips must match the ordered source media IDs.")
    try:
        intro_id = int(intro_media_id)
    except (TypeError, ValueError):
        raise EditPlanBuildError("The selected Parisa intro media ID is invalid.")
    if intro_id <= 0 or intro_id not in media_ids:
        raise EditPlanBuildError("The selected Parisa intro clip is not in the source collection.")
    if any(item.get("purpose") in PARISA_INTRO_PURPOSES | {"brand_intro"}
           for item in edit_plan["segments"] if isinstance(item, dict)):
        raise EditPlanBuildError("The draft already contains a Parisa or brand intro segment.")

    intro_index = media_ids.index(intro_id)
    try:
        duration = float(analyzed_clips[intro_index]["duration_seconds"])
    except (KeyError, TypeError, ValueError, IndexError):
        raise EditPlanBuildError("The selected Parisa intro duration could not be verified.")
    if not math.isfinite(duration) or not 1.0 <= duration <= 30.0:
        raise EditPlanBuildError("The dedicated Parisa intro clip must be between 1 and 30 seconds.")

    main_segments = [
        dict(segment) for segment in edit_plan["segments"]
        if isinstance(segment, dict) and int(segment.get("clip_index", -1)) != intro_index
    ]
    result = dict(edit_plan)
    result["segments"] = [
        {
            "purpose": intro_mode,
            "clip_index": intro_index,
            "start_seconds": 0.0,
            "end_seconds": round(duration, 3),
            "camera_motion": "none",
        },
        {
            "purpose": "brand_intro",
            "start_seconds": 0.0,
            "end_seconds": BRAND_INTRO_DURATION_SECONDS,
        },
        *main_segments,
    ]
    result["contains_parisa_intro"] = True
    result["contains_brand_intro"] = True
    result["parisa_intro_media_id"] = intro_id
    result["parisa_intro_mode"] = intro_mode
    result["review_required"] = True
    return result
