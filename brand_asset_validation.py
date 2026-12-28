"""Validation rules for the approved Oveixshow logo-motion asset."""
from __future__ import annotations

import math


APPROVED_LOGO_MOTION_DURATION_SECONDS = 8.04
DURATION_TOLERANCE_SECONDS = 0.10
ASPECT_RATIO = 16 / 9
ASPECT_RATIO_TOLERANCE = 0.02


def validate_logo_motion_metadata(duration_seconds: float, width: int, height: int) -> None:
    """Raise ValueError unless a media probe matches the approved logo-motion format."""
    try:
        duration = float(duration_seconds)
        w = int(width)
        h = int(height)
    except (TypeError, ValueError):
        raise ValueError("Logo-motion duration and dimensions must be numeric.")
    if not math.isfinite(duration) or abs(duration - APPROVED_LOGO_MOTION_DURATION_SECONDS) > DURATION_TOLERANCE_SECONDS + 1e-9:
        raise ValueError("The approved logo-motion must be 8.04 seconds long (±0.10 seconds).")
    if w <= 0 or h <= 0 or abs(w / h - ASPECT_RATIO) > ASPECT_RATIO_TOLERANCE:
        raise ValueError("The approved logo-motion must use a 16:9 landscape aspect ratio.")
