"""Compose accurate Persian titles onto generated Oveixshow thumbnail backgrounds."""
import io
import os
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, features


FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
)


class ThumbnailCompositionError(ValueError):
    """Raised when a readable, correctly shaped Persian thumbnail cannot be composed."""


def _load_font(size):
    candidates = []
    configured = os.environ.get("OVEIXSHOW_FONT_PATH", "").strip()
    if configured:
        candidates.append(configured)
    candidates.extend(FONT_CANDIDATES)
    for candidate in candidates:
        if Path(candidate).is_file():
            try:
                if not features.check_feature("raqm"):
                    raise ThumbnailCompositionError(
                        "Pillow was built without RAQM; install a Pillow build with libraqm for Persian RTL shaping."
                    )
                return ImageFont.truetype(
                    candidate, size=size, layout_engine=ImageFont.Layout.RAQM
                )
            except OSError:
                continue
    raise ThumbnailCompositionError(
        "No Persian-capable TTF font found. Set OVEIXSHOW_FONT_PATH to a licensed Persian font."
    )


def ensure_persian_font_ready():
    """Fail before any paid image request if Persian shaping or font support is unavailable."""
    if not features.check_feature("raqm"):
        raise ThumbnailCompositionError(
            "Pillow was built without RAQM; install a Pillow build with libraqm for Persian RTL shaping."
        )
    _load_font(64)
    return True


def _wrap_title(title, font, max_width, draw, max_lines=3):
    words = re.sub(r"\s+", " ", str(title or "")).strip().split(" ")
    if not words or not words[0]:
        raise ThumbnailCompositionError("A non-empty Persian title is required.")
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox(
                (0, 0), candidate, font=font, stroke_width=2,
                direction="rtl", language="fa"
            )[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        return None
    return lines


def compose_persian_thumbnail(png_bytes, title, target):
    """Overlay a shaped Persian title on a PNG, retaining the original aspect ratio."""
    if target not in {"long_video", "short"}:
        raise ThumbnailCompositionError("Unsupported thumbnail target.")
    title = re.sub(r"[\x00-\x1f\x7f]", " ", str(title or "")).strip()
    if not title or len(title) > 180:
        raise ThumbnailCompositionError("Persian title must contain 1 to 180 characters.")

    try:
        image = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    except Exception as exc:
        raise ThumbnailCompositionError("Thumbnail background could not be decoded.") from exc
    width, height = image.size
    expected = 16 / 9 if target == "long_video" else 9 / 16
    if width < 700 or height < 700 or abs((width / height) - expected) / expected > 0.015:
        raise ThumbnailCompositionError("Thumbnail background dimensions do not match the selected format.")

    draw = ImageDraw.Draw(image, "RGBA")
    max_text_width = int(width * 0.84)
    selected = None
    for size in range(int(height * 0.105), max(30, int(height * 0.045)), -2):
        font = _load_font(size)
        lines = _wrap_title(title, font, max_text_width, draw)
        if lines is None:
            continue
        boxes = [draw.textbbox(
            (0, 0), line, font=font, stroke_width=max(2, size // 24),
            direction="rtl", language="fa"
        ) for line in lines]
        line_heights = [box[3] - box[1] for box in boxes]
        spacing = max(8, int(size * 0.28))
        block_height = sum(line_heights) + spacing * (len(lines) - 1)
        if block_height <= height * 0.28:
            selected = (font, lines, line_heights, spacing, block_height, size)
            break
    if selected is None:
        raise ThumbnailCompositionError("Title is too long to fit safely on this thumbnail.")

    font, lines, line_heights, spacing, block_height, font_size = selected
    center_y = int(height * (0.69 if target == "long_video" else 0.72))
    pad_x = int(width * 0.035)
    pad_y = max(18, int(font_size * 0.42))
    panel_width = min(int(width * 0.92), max_text_width + pad_x * 2)
    panel_height = block_height + pad_y * 2
    left = (width - panel_width) // 2
    top = max(int(height * 0.48), min(height - panel_height - int(height * 0.04), center_y - panel_height // 2))
    right = left + panel_width
    bottom = top + panel_height

    # A restrained translucent panel keeps Persian letters readable on busy imagery.
    draw.rounded_rectangle(
        (left, top, right, bottom),
        radius=max(18, int(font_size * 0.28)),
        fill=(5, 8, 18, 176),
        outline=(255, 255, 255, 72),
        width=max(2, width // 700),
    )
    y = top + pad_y
    for line, line_height in zip(lines, line_heights):
        x = width // 2
        draw.text(
            (x + 3, y + line_height // 2 + 4),
            line,
            font=font,
            anchor="mm",
            fill=(0, 0, 0, 190),
            stroke_width=max(3, font_size // 18),
            stroke_fill=(0, 0, 0, 210),
            direction="rtl",
            language="fa",
        )
        draw.text(
            (x, y + line_height // 2),
            line,
            font=font,
            anchor="mm",
            fill=(255, 255, 255, 255),
            stroke_width=max(2, font_size // 24),
            stroke_fill=(18, 22, 34, 255),
            direction="rtl",
            language="fa",
        )
        y += line_height + spacing

    output = io.BytesIO()
    image.convert("RGB").save(output, format="PNG", optimize=True)
    return output.getvalue(), width, height
