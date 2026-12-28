"""Explainable editorial pacing suggestions built from deterministic media signals.

Suggestions are advisory: they do not infer story meaning and never modify
source media. A storyboard/transcript-aware planner must approve the result.
"""
from __future__ import annotations

from typing import Any


PACE_PROFILES = {
    "calm": {"shot_min": 5.0, "shot_target": 8.0, "shot_max": 12.0},
    "balanced": {"shot_min": 3.0, "shot_target": 5.0, "shot_max": 8.0},
    "energetic": {"shot_min": 1.5, "shot_target": 2.8, "shot_max": 4.5},
}


class EditorialPlanningError(ValueError):
    """Raised when editorial planning inputs are invalid."""


def _nearest_grid(value: float, interval: float) -> float:
    return round(value / interval) * interval


def suggest_editorial_cuts(
    analysis: dict[str, Any],
    *,
    pace: str = "balanced",
    music_bpm: float | None = None,
    max_segments: int = 50,
    protected_intervals: list[dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Suggest a shot rhythm from scene boundaries and silence edges.

    If BPM is supplied by an upstream beat detector/editor, cuts are gently
    aligned to beat intervals. This function does not detect BPM itself.
    """
    if pace not in PACE_PROFILES:
        raise EditorialPlanningError("Pace must be calm, balanced, or energetic.")
    if not isinstance(max_segments, int) or isinstance(max_segments, bool) or not 1 <= max_segments <= 100:
        raise EditorialPlanningError("max_segments must be between 1 and 100.")
    duration = float(analysis.get("duration_seconds", 0))
    if duration <= 0 or duration > 1800:
        raise EditorialPlanningError("Analysis duration is outside supported bounds.")
    if music_bpm is not None and not 50 <= float(music_bpm) <= 200:
        raise EditorialPlanningError("Music BPM must be between 50 and 200.")

    profile = PACE_PROFILES[pace]
    protected = []
    if protected_intervals is not None:
        if not isinstance(protected_intervals, list) or len(protected_intervals) > 200:
            raise EditorialPlanningError("protected_intervals must contain at most 200 timed intervals.")
        for interval in protected_intervals:
            if not isinstance(interval, dict):
                raise EditorialPlanningError("Each protected interval must be an object.")
            try:
                start = float(interval["start_seconds"])
                end = float(interval["end_seconds"])
            except (KeyError, TypeError, ValueError):
                raise EditorialPlanningError("Protected intervals require numeric start_seconds and end_seconds.")
            if not 0 <= start < end <= duration:
                raise EditorialPlanningError("A protected interval is outside the source duration.")
            protected.append((start, end))
        protected.sort()
        merged = []
        for start, end in protected:
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        protected = merged

    def inside_protected(point: float) -> bool:
        return any(start + 0.03 < point < end - 0.03 for start, end in protected)

    scene_points = analysis.get("scene_change_candidates") or []
    silence = analysis.get("silence_intervals") or []
    candidates: list[tuple[float, str, float]] = []
    for point in scene_points:
        point = float(point)
        if 0 < point < duration:
            candidates.append((point, "scene_change", 1.0))
    for interval in silence:
        start = float(interval.get("start_seconds", -1))
        end = float(interval.get("end_seconds", -1))
        if 0 < start < duration:
            candidates.append((start, "silence_start", 0.7))
        if 0 < end < duration:
            candidates.append((end, "silence_end", 0.7))

    for start, end in protected:
        candidates.append((start, "speech_boundary_start", 0.9))
        candidates.append((end, "speech_boundary_end", 0.9))

    candidates = [item for item in candidates if not inside_protected(item[0])]

    beat_interval = 60.0 / float(music_bpm) if music_bpm is not None else None
    if beat_interval:
        aligned = []
        for point, kind, confidence in candidates:
            # Speech boundaries are hard dialogue-safety constraints, not
            # aesthetic cut candidates: never move them onto a beat grid.
            if kind.startswith("speech_boundary"):
                aligned.append((point, kind, confidence))
                continue
            grid_point = _nearest_grid(point, beat_interval)
            if abs(grid_point - point) <= min(0.18, beat_interval * 0.20):
                aligned.append((grid_point, f"{kind}_near_beat", confidence + 0.15))
            else:
                aligned.append((point, kind, confidence))
        # Beat snapping can move an otherwise-safe visual cut into dialogue.
        # Re-check after alignment so protected speech always wins.
        candidates = [item for item in aligned if not inside_protected(item[0])]

    # Collapse near-duplicate boundaries, preferring scene changes and
    # beat-aligned points. Keep only boundaries that create plausible shots.
    candidates.sort(key=lambda item: (item[0], -item[2]))
    boundaries: list[tuple[float, str, float]] = []
    for item in candidates:
        if boundaries and item[0] - boundaries[-1][0] < 0.35:
            if item[2] > boundaries[-1][2]:
                boundaries[-1] = item
        else:
            boundaries.append(item)

    selected: list[tuple[float, str, float]] = []
    cursor = 0.0
    while duration - cursor > profile["shot_max"]:
        eligible = [
            item for item in boundaries
            if profile["shot_min"] <= item[0] - cursor <= profile["shot_max"]
        ]
        if eligible:
            chosen = min(
                eligible,
                key=lambda item: (
                    abs((item[0] - cursor) - profile["shot_target"]) -
                    (0.35 if "scene_change" in item[1] else 0.0) -
                    (0.20 if "near_beat" in item[1] else 0.0)
                )
            )
            cut, reason, confidence = chosen
        else:
            target = min(duration, cursor + profile["shot_target"])
            safe_edges = [
                (edge, label) for start, end in protected
                for edge, label in ((start, "speech_boundary_start"), (end, "speech_boundary_end"))
                if profile["shot_min"] <= edge - cursor <= profile["shot_max"]
            ]
            if safe_edges:
                cut, reason = min(safe_edges, key=lambda item: abs(item[0] - target))
                confidence = 0.9
            else:
                cut = target
                reason, confidence = "pacing_fallback_no_boundary", 0.35
        if inside_protected(cut):
            # A fallback must never split a protected spoken/action interval.
            safe_edges = [
                edge for start, end in protected for edge in (start, end)
                if profile["shot_min"] <= edge - cursor <= profile["shot_max"]
            ]
            if not safe_edges:
                break
            cut = min(safe_edges, key=lambda edge: abs(edge - (cursor + profile["shot_target"])))
            reason, confidence = "speech_boundary_fallback", 0.85
        if cut <= cursor or cut >= duration:
            break
        selected.append((cut, reason, confidence))
        cursor = cut
        if len(selected) >= max_segments - 1:
            break

    segments = []
    starts = [0.0] + [item[0] for item in selected]
    ends = [item[0] for item in selected] + [duration]
    for index, (start, end) in enumerate(zip(starts, ends)):
        if end <= start:
            continue
        cut_info = selected[index] if index < len(selected) else None
        if pace == "energetic":
            motion = "slow_push_in" if index % 2 == 0 else "none"
        elif pace == "balanced":
            motion = "slow_push_in" if index % 3 == 1 else "none"
        else:
            motion = "none"
        segments.append({
            "start_seconds": round(start, 3),
            "end_seconds": round(end, 3),
            "duration_seconds": round(end - start, 3),
            "outgoing_cut_reason": cut_info[1] if cut_info else "clip_end",
            "confidence": round(cut_info[2], 2) if cut_info else 1.0,
            "camera_motion": motion,
        })

    return {
        "pace": pace,
        "music_bpm": float(music_bpm) if music_bpm is not None else None,
        "beat_alignment": "advisory" if beat_interval else "not_configured",
        "segments": segments,
        "decision_notes": [
            "Shot boundaries are pacing suggestions, not semantic story edits.",
            "A supplied BPM is used only for gentle beat alignment; BPM is not detected here.",
            "Protected transcript/action intervals are not cut internally; their edges are preferred when feasible.",
            "Review dialogue, action continuity, and emotional timing before rendering.",
        ],
    }
