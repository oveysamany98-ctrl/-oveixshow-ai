"""Fail-closed quality gates for final MP4 video/audio/subtitle deliverables."""
from __future__ import annotations

import math
import re


class MediaQualityError(ValueError):
    """Raised when a final media artifact fails a delivery-quality gate."""


def _number(value, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise MediaQualityError(f"{label} is missing or not numeric.") from exc
    if not math.isfinite(result):
        raise MediaQualityError(f"{label} must be finite.")
    return result


def validate_probe_report(
    report: dict, *, expected_width: int, expected_height: int,
    subtitles_required: bool, expected_duration: float | None = None,
) -> dict:
    """Validate the final MP4; captions must be burned into frames, never a second subtitle track."""
    if not isinstance(report, dict):
        raise MediaQualityError("ffprobe did not return a valid media report.")
    streams = report.get("streams")
    if not isinstance(streams, list):
        raise MediaQualityError("Final MP4 has no readable stream inventory.")
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    subtitles = [s for s in streams if s.get("codec_type") == "subtitle"]
    if len(videos) != 1:
        raise MediaQualityError("Final MP4 must contain exactly one video stream.")
    if len(audios) != 1:
        raise MediaQualityError("Final MP4 must contain exactly one mixed audio stream.")
    if subtitles:
        if subtitles_required:
            raise MediaQualityError(
                "Persian subtitles must be burned into video frames; embedded subtitle tracks are not allowed."
            )
        raise MediaQualityError("Unexpected embedded subtitle tracks were found in an output with subtitles disabled.")
    video, audio = videos[0], audios[0]
    if str(video.get("codec_name", "")).lower() != "h264":
        raise MediaQualityError("Final video codec must be H.264.")
    if str(video.get("pix_fmt", "")).lower() != "yuv420p":
        raise MediaQualityError("Final video pixel format must be yuv420p for broad playback compatibility.")
    width, height = int(video.get("width", 0)), int(video.get("height", 0))
    if width < 320 or height < 320 or width % 2 or height % 2:
        raise MediaQualityError("Final video dimensions must be even and at least 320×320.")
    if (width, height) != (int(expected_width), int(expected_height)):
        raise MediaQualityError("Final video dimensions changed unexpectedly during muxing.")
    fps_text = str(video.get("avg_frame_rate") or video.get("r_frame_rate") or "0/1")
    try:
        numerator, denominator = fps_text.split("/", 1)
        fps = float(numerator) / float(denominator)
    except (ValueError, ZeroDivisionError):
        fps = 0.0
    if not math.isfinite(fps) or not 15 <= fps <= 60:
        raise MediaQualityError("Final video frame rate must be between 15 and 60 FPS.")
    if str(audio.get("codec_name", "")).lower() != "aac":
        raise MediaQualityError("Final audio codec must be AAC.")
    sample_rate = int(audio.get("sample_rate", 0))
    channels = int(audio.get("channels", 0))
    if sample_rate not in {24000, 32000, 44100, 48000} or channels not in {1, 2}:
        raise MediaQualityError("Final audio must be mono/stereo AAC at a supported sample rate.")
    duration = _number(report.get("format", {}).get("duration"), "Container duration")
    video_duration = _number(video.get("duration", duration), "Video duration")
    audio_duration = _number(audio.get("duration", duration), "Audio duration")
    if duration <= 0 or duration > 1800:
        raise MediaQualityError("Final MP4 duration must be between 0 and 30 minutes.")
    if abs(video_duration - duration) > 0.35 or abs(audio_duration - duration) > 0.50:
        raise MediaQualityError(
            "Video/audio/container durations are not synchronized "
            f"(container={duration:.3f}s, video={video_duration:.3f}s, "
            f"audio={audio_duration:.3f}s; allowed video drift=0.350s, "
            "audio drift=0.500s)."
        )
    if expected_duration is not None and abs(duration - float(expected_duration)) > 0.75:
        raise MediaQualityError("Final MP4 duration differs from the requested render duration.")
    # ffprobe cannot prove text is visibly burned into frames. The mux path
    # applies the subtitles video filter; this gate ensures no duplicate track
    # remains for players to render a second time.
    subtitle_codec = None
    size = int(report.get("format", {}).get("size", 0) or 0)
    if size < 20_000:
        raise MediaQualityError("Final MP4 is unexpectedly small.")
    return {
        "width": width, "height": height, "fps": round(fps, 3),
        "duration_seconds": round(duration, 3),
        "video_codec": "h264", "pixel_format": "yuv420p",
        "audio_codec": "aac", "audio_sample_rate": sample_rate,
        "audio_channels": channels, "subtitle_codec": subtitle_codec,
        "subtitle_mode": "burned_in_only" if subtitles_required else "none",
        "file_size_bytes": size,
    }


def validate_audio_levels(stderr: str, *, peak_ceiling_db: float = -0.1,
                          mean_floor_db: float = -55.0) -> dict:
    """Reject silent or clipping audio using FFmpeg volumedetect diagnostics."""
    output = stderr or ""
    peak_match = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", output)
    mean_match = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", output)
    if not peak_match or not mean_match:
        raise MediaQualityError("FFmpeg could not measure final audio levels.")
    peak, mean = float(peak_match.group(1)), float(mean_match.group(1))
    if not math.isfinite(peak) or not math.isfinite(mean):
        raise MediaQualityError("Final audio level measurements are not finite.")
    if peak <= -90 or mean <= mean_floor_db:
        raise MediaQualityError("Final audio is silent or too quiet.")
    if peak > peak_ceiling_db:
        raise MediaQualityError("Final audio peak exceeds the clipping safety ceiling.")
    return {"peak_dbfs": round(peak, 2), "mean_dbfs": round(mean, 2)}


def validate_black_frame_diagnostics(stderr: str, duration_seconds: float,
                                     *, max_black_fraction: float = 0.90) -> dict:
    """Reject a fully/mostly black render while allowing brief fades and transitions."""
    duration = _number(duration_seconds, "Video duration")
    intervals = []
    for match in re.finditer(
        r"black_start:\s*(-?\d+(?:\.\d+)?).*?black_end:\s*(-?\d+(?:\.\d+)?)",
        stderr or "",
    ):
        start, end = float(match.group(1)), float(match.group(2))
        if math.isfinite(start) and math.isfinite(end) and end > start:
            intervals.append((max(0.0, start), min(duration, end)))
    black_seconds = sum(max(0.0, end - start) for start, end in intervals)
    fraction = min(1.0, black_seconds / duration) if duration > 0 else 1.0
    if fraction > max_black_fraction:
        raise MediaQualityError("Final video is mostly black; visual render failed quality control.")
    return {"black_seconds_detected": round(black_seconds, 3),
            "black_fraction": round(fraction, 4)}
