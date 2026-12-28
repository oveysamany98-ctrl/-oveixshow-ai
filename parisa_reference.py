"""Validation helpers for the owner-managed Parisa reference image.

Only image container signatures are inspected here. Face detection and identity
embeddings are intentionally handled by a separate, optional local model adapter.
"""
from __future__ import annotations

from pathlib import Path

MAX_REFERENCE_IMAGE_BYTES = 15 * 1024 * 1024
_ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def detect_reference_image_format(data: bytes, file_name: str = "") -> str:
    """Return jpeg/png/webp only when bytes and any supplied extension agree."""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise ValueError("Reference image is empty.")
    if len(data) > MAX_REFERENCE_IMAGE_BYTES:
        raise ValueError("Reference image exceeds the 15 MB limit.")

    raw = bytes(data)
    suffix = Path(str(file_name or "")).suffix.lower()
    if suffix and suffix not in _ALLOWED_SUFFIXES:
        raise ValueError("Reference image must be JPG, PNG, or WebP.")

    if raw.startswith(b"\xff\xd8\xff"):
        image_format = "jpeg"
    elif raw.startswith(b"\x89PNG\r\n\x1a\n"):
        image_format = "png"
    elif (
        len(raw) >= 12
        and raw[:4] == b"RIFF"
        and raw[8:12] == b"WEBP"
    ):
        image_format = "webp"
    else:
        raise ValueError("File bytes are not a supported JPG, PNG, or WebP image.")

    expected_suffixes = {
        "jpeg": {".jpg", ".jpeg"},
        "png": {".png"},
        "webp": {".webp"},
    }
    if suffix and suffix not in expected_suffixes[image_format]:
        raise ValueError("Image extension does not match the actual file format.")
    return image_format
