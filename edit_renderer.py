"""Low-memory FFmpeg renderer for validated user-owned clip edit plans."""
from __future__ import annotations
import re
import math
import subprocess
from pathlib import Path
from typing import Any

class EditRenderError(RuntimeError):
    """Raised when an edit plan cannot be rendered safely."""

def _safe_output_name(value: str) -> str:
    name = Path(str(value or "oveixshow_edit.mp4")).name[:100]
    if not name.lower().endswith(".mp4"):
        name += ".mp4"
    if not re.fullmatch(r"[A-Za-z0-9_.\-\u0600-\u06FF ]+\.mp4", name):
        raise EditRenderError("Output name contains unsupported characters.")
    return name

def validate_edit_plan_structure(edit_plan: dict[str, Any], source_count: int) -> None:
    """Validate EDL structure without downloading media or invoking FFmpeg."""
    if not isinstance(edit_plan, dict):
        raise EditRenderError("Edit plan must be an object.")
    if not isinstance(source_count, int) or isinstance(source_count, bool) or not 1 <= source_count <= 40:
        raise EditRenderError("Source count must be between 1 and 40.")
    aspect = edit_plan.get("target_aspect_ratio")
    if aspect not in {"16:9", "9:16"}:
        raise EditRenderError("Unsupported target aspect ratio.")
    segments = edit_plan.get("segments")
    if not isinstance(segments, list) or not 1 <= len(segments) <= 100:
        raise EditRenderError("Edit plan must contain between 1 and 100 segments.")

    allowed_purposes = {
        "main_content", "short_highlight", "parisa_on_screen_intro", "parisa_voice_intro",
        "parisa_on_screen_outro", "parisa_on_screen", "brand_intro"
    }
    brand_positions = []
    parisa_positions = []
    outro_positions = []
    presenter_clip_indices = []
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise EditRenderError(f"Segment {index + 1} must be an object.")
        purpose = segment.get("purpose", "main_content")
        if purpose not in allowed_purposes:
            raise EditRenderError(f"Segment {index + 1} has an unsupported purpose.")
        try:
            start = float(segment.get("start_seconds", -1))
            end = float(segment.get("end_seconds", 0))
        except (TypeError, ValueError):
            raise EditRenderError(f"Segment {index + 1} has invalid timing.")
        if not math.isfinite(start) or not math.isfinite(end):
            raise EditRenderError(f"Segment {index + 1} timing must be finite.")
        if start < 0 or end <= start or end - start > 1800:
            raise EditRenderError(f"Segment {index + 1} has invalid timing.")
        if purpose == "short_highlight" and aspect != "9:16":
            raise EditRenderError("Short-highlight segments are allowed only in 9:16 outputs.")
        if purpose in {"parisa_on_screen_intro", "parisa_voice_intro"}:
            parisa_positions.append(index)
            if index != 0:
                raise EditRenderError("Parisa's introduction must be the first segment of a long-form video.")
            if end - start < 1.0 or end - start > 30.0:
                raise EditRenderError("Parisa's introduction segment must be between 1 and 30 seconds.")
            presenter_clip_indices.append(segment.get("clip_index"))
        if purpose == "parisa_on_screen":
            if aspect != "16:9":
                raise EditRenderError("Visible Parisa body scenes are allowed only in 16:9 long-form videos.")
        if purpose == "parisa_on_screen_outro":
            outro_positions.append(index)
            if aspect != "16:9":
                raise EditRenderError("Parisa's on-screen outro is allowed only in 16:9 long-form videos.")
            if index != len(segments) - 1:
                raise EditRenderError("Parisa's on-screen outro must be the final segment.")
            if end - start < 1.0 or end - start > 30.0:
                raise EditRenderError("Parisa's on-screen outro segment must be between 1 and 30 seconds.")
            presenter_clip_indices.append(segment.get("clip_index"))
        if purpose == "brand_intro":
            brand_positions.append(index)
            if aspect != "16:9" or index == 0 or start != 0 or abs(end - 8.04) > 0.10:
                raise EditRenderError("The 8.04-second brand intro is allowed only in 16:9 after Parisa's intro.")
        else:
            clip_index = segment.get("clip_index")
            if (not isinstance(clip_index, int) or isinstance(clip_index, bool)
                    or not 0 <= clip_index < source_count):
                raise EditRenderError(f"Segment {index + 1} references an unknown source clip.")
        if segment.get("camera_motion", "none") not in {"none", "slow_push_in", "slow_pull_out"}:
            raise EditRenderError(f"Segment {index + 1} has an unsupported camera motion preset.")

    if len(parisa_positions) > 1:
        raise EditRenderError("Only one Parisa introduction segment is allowed.")
    if len(outro_positions) > 1:
        raise EditRenderError("Only one Parisa on-screen outro segment is allowed.")
    if len(presenter_clip_indices) != len(set(presenter_clip_indices)):
        raise EditRenderError("Parisa's intro and outro must use separate source clips.")
    if aspect == "9:16" and (parisa_positions or brand_positions or outro_positions):
        raise EditRenderError("Shorts must not contain the Parisa long-form opening or logo motion.")
    if parisa_positions and not brand_positions:
        raise EditRenderError("A Parisa introduction must be followed immediately by the approved brand-intro segment.")
    if len(brand_positions) > 1:
        raise EditRenderError("Only one approved brand-intro segment is allowed.")
    if brand_positions:
        previous = segments[brand_positions[0] - 1].get("purpose", "main_content")
        if previous not in {"parisa_on_screen_intro", "parisa_voice_intro"}:
            raise EditRenderError(
                "The logo motion requires an immediately preceding Parisa on-screen or confirmed voice-intro segment."
            )
    if aspect == "16:9" and not parisa_positions:
        raise EditRenderError("Every long-form 16:9 video must begin with Parisa's on-screen or voice introduction.")


def build_segment_command(ffmpeg: str, source_path: str, output_path: str,
                          start_seconds: float, end_seconds: float,
                          aspect_ratio: str, preserve_audio: bool = False,
                          camera_motion: str = "none") -> list[str]:
    """Build one bounded segment command with retained or normalized-silent audio."""
    start, end = float(start_seconds), float(end_seconds)
    if aspect_ratio not in {"16:9", "9:16"}:
        raise EditRenderError("Aspect ratio must be 16:9 or 9:16.")
    if camera_motion not in {"none", "slow_push_in", "slow_pull_out"}:
        raise EditRenderError("Unsupported camera motion preset.")
    if start < 0 or end <= start or end - start > 1800:
        raise EditRenderError("Segment timing is outside allowed bounds.")
    width, height = (1280, 720) if aspect_ratio == "16:9" else (720, 1280)
    duration = end - start
    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-threads", "1", "-filter_threads", "1",
        "-ss", f"{start:.3f}", "-i", str(source_path),
    ]
    if not preserve_audio:
        # Normalize ordinary footage to a silent stereo track so every
        # segment has the same audio topology for concat.
        command += [
            "-f", "lavfi", "-t", f"{duration:.3f}",
            "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        ]
    command += ["-t", f"{duration:.3f}"]
    if aspect_ratio == "9:16":
        # Preserve the complete source image as a foreground layer while a
        # blurred, cropped copy fills the portrait canvas. This avoids both
        # letterboxing and destructive center-cropping of landscape footage.
        portrait_filter = (
            "[0:v]split=2[background][foreground];"
            "[background]scale=720:1280:force_original_aspect_ratio=increase,"
            "crop=720:1280,boxblur=12:6[background];"
            "[foreground]scale=720:1280:force_original_aspect_ratio=decrease[foreground];"
            "[background][foreground]overlay=(W-w)/2:(H-h)/2,"
            "setsar=1,fps=30,format=yuv420p[composed];"
            f"[composed]{_camera_motion_filter(camera_motion, width, height)}[portrait]"
        )
        command += ["-filter_complex", portrait_filter, "-map", "[portrait]"]
    else:
        command += [
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                  f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,"
                  f"{_camera_motion_filter(camera_motion, width, height)}",
            "-map", "0:v:0",
        ]
    if preserve_audio:
        # Keep original audio for the approved logo asset and reviewed Shorts
        # highlights. Missing audio fails closed.
        command += ["-map", "0:a:0", "-af", "aresample=48000,apad"]
    else:
        command += ["-map", "1:a:0"]
    command += [
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-ar", "48000",
        "-threads", "1", "-pix_fmt", "yuv420p", "-r", "30",
        "-movflags", "+faststart", str(output_path),
    ]
    return command


def _camera_motion_filter(preset: str, width: int, height: int) -> str:
    """Return a bounded, subtle digital camera move at the output resolution."""
    if preset == "none":
        return "null"
    if preset == "slow_push_in":
        zoom = "min(zoom+0.00045,1.045)"
    elif preset == "slow_pull_out":
        zoom = "if(eq(on,1),1.045,max(1.0,zoom-0.00045))"
    else:
        raise EditRenderError("Unsupported camera motion preset.")
    return (
        f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps=30"
    )

def build_concat_command(ffmpeg: str, concat_list: str, output_path: str) -> list[str]:
    """Join identically normalized segments without another encode."""
    return [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-threads", "1", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-map", "0:v:0", "-map", "0:a:0",
        "-c", "copy", "-movflags", "+faststart", str(output_path),
    ]

def _verify_rendered_output(ffmpeg: str, output_path: Path, expected_duration: float,
                            aspect_ratio: str) -> None:
    """Decode the completed MP4 and verify its essential streams and geometry."""
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(output_path), "-f", "null", "-"],
        capture_output=True, text=True, timeout=180, check=False,
    )
    diagnostic = result.stderr or ""
    if result.returncode != 0:
        raise EditRenderError(
            f"Rendered MP4 failed its decode check: {diagnostic[-800:]}"
        )
    video_streams = re.findall(r"Stream #\d+:\d+.*Video:", diagnostic)
    audio_streams = re.findall(r"Stream #\d+:\d+.*Audio:", diagnostic)
    duration_match = re.search(
        r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", diagnostic
    )
    dimensions_match = re.search(r"(\d{2,5})x(\d{2,5})", diagnostic)
    if not video_streams or not audio_streams or not duration_match or not dimensions_match:
        raise EditRenderError("Rendered MP4 is missing a required audio/video stream or readable metadata.")
    hours, minutes, seconds = duration_match.groups()
    measured_duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    tolerance = max(0.50, 1.0 / 30.0 * 2)
    if abs(measured_duration - expected_duration) > tolerance:
        raise EditRenderError(
            f"Rendered MP4 duration mismatch: expected {expected_duration:.3f}s, "
            f"measured {measured_duration:.3f}s."
        )
    expected_dimensions = (1280, 720) if aspect_ratio == "16:9" else (720, 1280)
    measured_dimensions = (int(dimensions_match.group(1)), int(dimensions_match.group(2)))
    if measured_dimensions != expected_dimensions:
        raise EditRenderError(
            f"Rendered MP4 resolution mismatch: expected {expected_dimensions[0]}x{expected_dimensions[1]}, "
            f"measured {measured_dimensions[0]}x{measured_dimensions[1]}."
        )


def render_edit_plan(ffmpeg: str, source_paths: list[str],
                     clip_durations_seconds: list[float],
                     edit_plan: dict[str, Any], workdir: str,
                     output_name: str = "oveixshow_edit.mp4",
                     brand_intro_path: str | None = None) -> dict[str, Any]:
    """Render ordered segments from a locally validated edit plan.

    source_paths must use the same order as the clips passed to the validator.
    A single purpose="brand_intro" segment may use the separately supplied,
    verified brand_intro_path; it is never treated as a user clip.
    This function never downloads media. It retains original audio only for the approved brand intro and reviewed Shorts.\n    Parisa presenter clips and ordinary long-form footage are silent because the\n    separate narration track supplies all spoken dialogue.
    """
    segments = edit_plan.get("segments") if isinstance(edit_plan, dict) else None
    if (not source_paths or not isinstance(clip_durations_seconds, list)
            or len(clip_durations_seconds) != len(source_paths)):
        raise EditRenderError("Source files and matching verified durations are required.")
    validate_edit_plan_structure(edit_plan, len(source_paths))
    aspect = edit_plan["target_aspect_ratio"]
    brand_positions = [
        index for index, item in enumerate(segments)
        if isinstance(item, dict) and item.get("purpose") == "brand_intro"
    ]
    if len(brand_positions) > 1:
        raise EditRenderError("Only one approved brand-intro segment is allowed.")
    if brand_positions:
        brand_index = brand_positions[0]
        if aspect != "16:9" or brand_index == 0:
            raise EditRenderError("The brand intro is allowed only in landscape long-form edits, after Parisa's intro.")
        preceding_purpose = (
            segments[brand_index - 1].get("purpose")
            if isinstance(segments[brand_index - 1], dict) else None
        )
        if preceding_purpose not in {"parisa_on_screen_intro", "parisa_voice_intro"}:
            raise EditRenderError(
                "The logo motion requires an immediately preceding Parisa on-screen or confirmed voice-intro segment."
            )

    # Validate every segment before invoking FFmpeg, so invalid plans fail
    # without partially rendering earlier segments.
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise EditRenderError(f"Segment {index + 1} must be an object.")
        purpose = segment.get("purpose")
        start = float(segment.get("start_seconds", -1))
        end = float(segment.get("end_seconds", 0))
        if purpose == "brand_intro":
            if brand_intro_path is None:
                raise EditRenderError("The approved brand logo-motion asset is not configured.")
            if start != 0 or abs(end - 8.04) > 0.10:
                raise EditRenderError("The brand intro must use the approved 8.04-second duration.")
            source = Path(brand_intro_path)
            duration = 8.04
        else:
            clip_index = segment.get("clip_index")
            if not isinstance(clip_index, int) or isinstance(clip_index, bool) or not 0 <= clip_index < len(source_paths):
                raise EditRenderError(f"Segment {index + 1} references an unknown source clip.")
            duration = float(clip_durations_seconds[clip_index])
            source = Path(source_paths[clip_index])
        if duration <= 0 or start < 0 or end <= start or end - start > 1800 or end > duration + 0.05:
            raise EditRenderError(f"Segment {index + 1} has invalid or out-of-range timing.")
        if not source.is_file() or source.stat().st_size == 0:
            raise EditRenderError(f"Source for segment {index + 1} is missing or empty.")
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    rendered, total_duration = [], 0.0
    for index, segment in enumerate(segments):
        purpose = segment.get("purpose")
        start, end = float(segment.get("start_seconds", -1)), float(segment.get("end_seconds", 0))
        if purpose == "brand_intro":
            if brand_intro_path is None:
                raise EditRenderError("The approved brand logo-motion asset is not configured.")
            if start != 0 or abs(end - 8.04) > 0.10:
                raise EditRenderError("The brand intro must use the approved 8.04-second duration.")
            source = Path(brand_intro_path)
            if not source.is_file() or source.stat().st_size == 0:
                raise EditRenderError("The approved brand logo-motion asset is missing or empty.")
            duration = 8.04
        else:
            clip_index = segment.get("clip_index")
            if not isinstance(clip_index, int) or isinstance(clip_index, bool) or not 0 <= clip_index < len(source_paths):
                raise EditRenderError(f"Segment {index + 1} references an unknown source clip.")
            duration = float(clip_durations_seconds[clip_index])
            source = Path(source_paths[clip_index])
            if duration <= 0 or end > duration + 0.05:
                raise EditRenderError(f"Segment {index + 1} has invalid or out-of-range timing.")
        if start < 0 or end <= start or end - start > 1800 or end > duration + 0.05:
            raise EditRenderError(f"Segment {index + 1} has invalid or out-of-range timing.")
        if not source.is_file() or source.stat().st_size == 0:
            raise EditRenderError(f"Source for segment {index + 1} is missing or empty.")
        target = work / f"edit_segment_{index:03d}.mp4"
        # Parisa's spoken lines are supplied by the full narration track.
        # Mute presenter source clips to avoid duplicate or unsynchronised dialogue.
        preserve_audio = purpose in {"brand_intro", "short_highlight"}
        command = build_segment_command(
            ffmpeg, str(source), str(target), start, end, aspect,
            preserve_audio=preserve_audio,
            camera_motion=(segment.get("camera_motion", "none")
                           if purpose not in {"brand_intro", "parisa_on_screen_intro",
                                               "parisa_voice_intro", "parisa_on_screen_outro",
                                               "parisa_on_screen"}
                           else "none"),
        )
        result = subprocess.run(command, capture_output=True, text=True, timeout=900, check=False)
        if result.returncode != 0 or not target.is_file() or target.stat().st_size == 0:
            raise EditRenderError(f"FFmpeg failed on edit segment {index + 1}: {(result.stderr or '')[-800:]}")
        rendered.append(target)
        total_duration += end - start
    concat_file = work / "edit_concat_list.txt"
    concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in rendered), encoding="utf-8")
    safe_name = _safe_output_name(output_name)
    output = work / safe_name
    result = subprocess.run(build_concat_command(ffmpeg, str(concat_file), str(output)),
                            capture_output=True, text=True, timeout=900, check=False)
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise EditRenderError(f"FFmpeg could not join rendered segments: {(result.stderr or '')[-800:]}")
    _verify_rendered_output(ffmpeg, output, total_duration, aspect)
    return {
        "success": True, "output_path": str(output), "file_name": safe_name,
        "file_size": output.stat().st_size, "segment_count": len(rendered),
        "brand_intro_count": len(brand_positions),
        "source_clip_count": len({int(item["clip_index"]) for item in segments if item.get("purpose") != "brand_intro"}),
        "duration_seconds": round(total_duration, 3),
        "resolution": "1280x720" if aspect == "16:9" else "720x1280",
        "frame_rate": 30,
        "audio": ("short_source_audio" if aspect == "9:16" else
                  "parisa_speech_from_narration; logo_motion_source_audio; presenter_video_audio_muted"),
    }
