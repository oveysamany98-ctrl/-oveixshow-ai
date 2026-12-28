"""Strict extraction and validation for Gemini-generated Oveixshow thumbnails."""
import base64
import binascii
import struct


MAX_THUMBNAIL_BYTES = 15 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ThumbnailImageError(ValueError):
    """Raised when an image-generation response is missing or unsafe to store."""


def extract_png_from_interaction(response, expected_ratio):
    """Extract one bounded PNG image and verify its IHDR aspect ratio."""
    if expected_ratio not in {"16:9", "9:16"}:
        raise ThumbnailImageError("Unsupported thumbnail aspect ratio.")

    images = []
    for step in response.get("steps", []) if isinstance(response, dict) else []:
        if not isinstance(step, dict) or step.get("type") != "model_output":
            continue
        for part in step.get("content", []):
            if isinstance(part, dict) and part.get("type") == "image":
                images.append(part)

    if len(images) != 1:
        raise ThumbnailImageError("Expected exactly one generated image.")
    image = images[0]
    if image.get("mime_type") != "image/png":
        raise ThumbnailImageError("Generated thumbnail must be PNG.")

    encoded = image.get("data")
    if not isinstance(encoded, str) or not encoded:
        raise ThumbnailImageError("Generated image data is missing.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ThumbnailImageError("Generated image data is not valid base64.") from exc

    if len(raw) < 33 or len(raw) > MAX_THUMBNAIL_BYTES:
        raise ThumbnailImageError("Generated PNG size is outside the allowed range.")
    if (
        not raw.startswith(PNG_SIGNATURE)
        or raw[8:12] != b"\x00\x00\x00\r"
        or raw[12:16] != b"IHDR"
        or raw[-8:-4] != b"IEND"
    ):
        raise ThumbnailImageError("Generated file is not a complete PNG structure.")

    width, height = struct.unpack(">II", raw[16:24])
    if width < 700 or height < 700:
        raise ThumbnailImageError("Generated thumbnail resolution is too small.")
    target_width, target_height = (16, 9) if expected_ratio == "16:9" else (9, 16)
    actual_ratio = width / height
    target_ratio = target_width / target_height
    if abs(actual_ratio - target_ratio) / target_ratio > 0.015:
        raise ThumbnailImageError("Generated thumbnail aspect ratio does not match the requested format.")

    return raw, width, height
