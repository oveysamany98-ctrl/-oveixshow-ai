"""Reusable FFmpeg/libass styling for readable Persian burned-in captions."""
from __future__ import annotations

import math
from pathlib import Path


DEFAULT_FONT_DIRS = (
    Path("/usr/share/fonts/truetype/noto"),
    Path("/usr/local/share/fonts"),
)


def find_persian_font_dir(candidates=DEFAULT_FONT_DIRS) -> Path:
    for directory in candidates:
        if not directory.is_dir():
            continue
        if any(directory.rglob("NotoSansArabic-Regular.ttf")):
            return directory
    raise FileNotFoundError(
        "Noto Sans Arabic is not installed. Install the fonts-noto-core package before rendering Persian captions."
    )


def subtitle_font_size(width: int, height: int) -> int:
    width, height = int(width), int(height)
    if width < 320 or height < 320:
        raise ValueError("Video dimensions are too small for readable burned-in captions.")
    return max(22, min(54, round(min(width, height) * 0.036)))


def build_persian_subtitle_filter(
    subtitle_path: str | Path,
    font_dir: str | Path,
    width: int,
    height: int,
) -> str:
    subtitle = Path(subtitle_path).resolve()
    fonts = Path(font_dir).resolve()
    if not subtitle.is_file() or subtitle.stat().st_size == 0:
        raise FileNotFoundError("Persian subtitle file is missing or empty.")
    if not fonts.is_dir() or not any(fonts.rglob("NotoSansArabic-Regular.ttf")):
        raise FileNotFoundError("Noto Sans Arabic font files are missing.")
    font_size = subtitle_font_size(width, height)
    margin_v = max(28, round(min(int(width), int(height)) * 0.055))
    # FFmpeg filter syntax uses ':' as a separator; escape it in absolute paths.
    subtitle_arg = str(subtitle).replace("\\", "\\\\").replace(":", "\\:")
    fonts_arg = str(fonts).replace("\\", "\\\\").replace(":", "\\:")
    style = (
        "FontName=Noto Sans Arabic,"
        f"FontSize={font_size},"
        "PrimaryColour=&H00FFFFFF,"
        "SecondaryColour=&H0000FFFF,"
        "OutlineColour=&H00101010,"
        "BackColour=&H80000000,"
        "BorderStyle=1,"
        "Outline=2.2,"
        "Shadow=0.8,"
        "Alignment=2,"
        f"MarginV={margin_v},"
        "WrapStyle=2,"
        "Bold=0"
    )
    return (
        f"subtitles=filename='{subtitle_arg}':fontsdir='{fonts_arg}':"
        f"force_style='{style}'"
    )


def validate_burnin_dimensions(width: int, height: int) -> None:
    if not math.isfinite(float(width)) or not math.isfinite(float(height)):
        raise ValueError("Video dimensions must be finite.")
    subtitle_font_size(width, height)
