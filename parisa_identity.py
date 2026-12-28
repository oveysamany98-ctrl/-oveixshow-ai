"""Fail-closed Parisa identity quality gate.

This module deliberately does not pretend to recognize faces without a configured
face-embedding model. A provider adapter supplies normalized face embeddings for
the canonical reference and sampled video frames.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

DEFAULT_IDENTITY_THRESHOLD = 0.62
DEFAULT_MIN_FACE_COVERAGE = 0.80
DEFAULT_MAX_FRAME_DRIFT = 0.18


def _unit_vector(values: Sequence[float]) -> tuple[float, ...]:
    if not values:
        raise ValueError("Face embedding is empty.")
    vector = tuple(float(value) for value in values)
    if any(not math.isfinite(value) for value in vector):
        raise ValueError("Face embedding contains a non-finite value.")
    norm = math.sqrt(sum(value * value for value in vector))
    if norm <= 1e-12:
        raise ValueError("Face embedding has zero magnitude.")
    return tuple(value / norm for value in vector)


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    a = _unit_vector(left)
    b = _unit_vector(right)
    if len(a) != len(b):
        raise ValueError("Face embeddings have different dimensions.")
    return max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))


def evaluate_parisa_identity(
    reference_embedding: Sequence[float] | None,
    frame_embeddings: Iterable[Sequence[float] | None],
    *,
    identity_threshold: float = DEFAULT_IDENTITY_THRESHOLD,
    min_face_coverage: float = DEFAULT_MIN_FACE_COVERAGE,
    max_frame_drift: float = DEFAULT_MAX_FRAME_DRIFT,
) -> dict:
    """Return an auditable decision; missing reference/model evidence never passes."""
    if reference_embedding is None:
        return {"status": "blocked", "code": "reference_not_registered",
                "accepted": False, "message": "Canonical Parisa reference is not registered."}
    if not 0.0 < identity_threshold <= 1.0:
        raise ValueError("identity_threshold must be in (0, 1].")
    if not 0.0 < min_face_coverage <= 1.0:
        raise ValueError("min_face_coverage must be in (0, 1].")
    if not 0.0 <= max_frame_drift <= 2.0:
        raise ValueError("max_frame_drift must be in [0, 2].")

    frames = list(frame_embeddings)
    if not frames:
        return {"status": "blocked", "code": "no_sampled_frames",
                "accepted": False, "message": "No face samples were provided."}

    reference = _unit_vector(reference_embedding)
    scores = []
    missing = 0
    for frame in frames:
        if frame is None:
            missing += 1
            continue
        score = cosine_similarity(reference, frame)
        scores.append(score)

    coverage = len(scores) / len(frames)
    if not scores or coverage < min_face_coverage:
        return {"status": "rejected", "code": "insufficient_face_coverage",
                "accepted": False, "face_coverage": coverage,
                "missing_face_samples": missing, "sample_count": len(frames)}

    minimum = min(scores)
    mean = sum(scores) / len(scores)
    drift = max(scores) - minimum
    accepted = minimum >= identity_threshold and drift <= max_frame_drift
    return {
        "status": "accepted" if accepted else "rejected",
        "code": "identity_consistent" if accepted else "identity_mismatch",
        "accepted": accepted,
        "face_coverage": round(coverage, 4),
        "minimum_similarity": round(minimum, 4),
        "mean_similarity": round(mean, 4),
        "frame_similarity_drift": round(drift, 4),
        "sample_count": len(frames),
        "matched_sample_count": len(scores),
        "missing_face_samples": missing,
        "thresholds": {
            "identity_similarity": identity_threshold,
            "minimum_face_coverage": min_face_coverage,
            "maximum_frame_drift": max_frame_drift,
        },
    }
