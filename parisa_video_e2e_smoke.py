"""Real CPU end-to-end smoke: Parisa TTS -> intro/logo timeline -> MP4 audio/subtitle mux."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import soundfile as sf

from audio_validation import narration_has_required_silence_intervals
from parisa_script_extractor import extract_spoken_persian_script, split_spoken_persian_script
from parisa_tts import generate_parisa_narration
from parisa_video_pipeline import compose_parisa_narration
from parisa_subtitles import build_parisa_srt
from subtitle_timing import parse_subtitle_timestamps


def run(command: list[str], *, timeout: int = 180) -> subprocess.CompletedProcess:
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "command failed")[-3000:])
    return result


def main() -> None:
    os.environ.setdefault("PARISA_TTS_NORMALIZATION", "brand_v_override")
    os.environ.setdefault("PARISA_TTS_SPEED", "0.96")
    os.environ.setdefault("PARISA_TTS_PITCH_SHIFT", "0.02")
    os.environ.setdefault("PARISA_TTS_PITCH_RANGE", "1.12")
    os.environ.setdefault("PARISA_TTS_THREADS", "2")
    package = """4. Full Persian spoken script for a 10–15 minute video.
[[PARISA_INTRO_BEGIN]]
سلام بچه‌ها! خوش اومدین به اویکس‌شو. من پریسا هستم و امروز می‌خوایم یک موضوع جالب رو با هم بررسی کنیم.
[[PARISA_INTRO_END]]
[[PARISA_MAIN_BEGIN]]
امروز با هم یک موضوع جذاب رو از چند زاویه بررسی می‌کنیم. اول سراغ نکته‌های مهم می‌ریم، بعد نمونه‌های واقعی رو می‌بینیم و در پایان نتیجه‌ای می‌گیریم که شاید نگاه شما رو به این موضوع تغییر بده. تا پایان ویدیو همراه من بمونید.
5. COMPLETE scene-by-scene storyboard covering the entire runtime.
[STORYBOARD_BEGIN]
این بخش نباید وارد صدای نریشن شود.
[VISUAL_BRIEFS_BEGIN]
This visual prompt must never be spoken.
"""
    spoken = extract_spoken_persian_script(package)
    intro_text, main_text = split_spoken_persian_script(spoken)
    model_dir = os.environ["PARISA_TTS_MODEL_DIR"]
    ffmpeg = __import__("imageio_ffmpeg").get_ffmpeg_exe()
    root = Path(os.environ.get("PARISA_E2E_OUTPUT_DIR", os.environ.get("RUNNER_TEMP", "/tmp"))) / "parisa-video-e2e"
    root.mkdir(parents=True, exist_ok=True)
    intro_wav, main_wav, composite_wav = root / "intro.wav", root / "main.wav", root / "composite.wav"
    intro_meta = generate_parisa_narration(intro_text, intro_wav, model_dir)
    main_meta = generate_parisa_narration(main_text, main_wav, model_dir)
    intro_duration = 9.0
    composite = compose_parisa_narration(
        intro_wav, main_wav, intro_duration, composite_wav, logo_duration_seconds=8.04
    )
    audio, sample_rate = sf.read(composite_wav, dtype="float32")
    audio_duration = len(audio) / sample_rate
    logo_interval = {
        "start_seconds": intro_duration,
        "end_seconds": intro_duration + 8.04,
    }
    silence_log = run([
        ffmpeg, "-hide_banner", "-i", str(composite_wav),
        "-af", "silencedetect=noise=-35dB:d=0.2", "-f", "null", "-"
    ])
    if not narration_has_required_silence_intervals(
        silence_log.stderr, [logo_interval], audio_duration
    ):
        raise RuntimeError("Composite narration did not preserve the full 8.04-second logo silence interval.")

    captions = root / "captions.srt"
    subtitle_text = build_parisa_srt(
        intro_meta["caption_chunks"], main_meta["caption_chunks"],
        intro_duration, 8.04, audio_duration,
    )
    captions.write_text(subtitle_text, encoding="utf-8")
    subtitle_cues = parse_subtitle_timestamps(subtitle_text, audio_duration)
    if len(subtitle_cues) != len(intro_meta["caption_chunks"]) + len(main_meta["caption_chunks"]):
        raise RuntimeError("Generated Persian SRT cue count does not match the actual TTS speech chunks.")
    if any(cue["start_seconds"] < intro_duration + 8.04 and cue["end_seconds"] > intro_duration
           for cue in subtitle_cues):
        raise RuntimeError("A Persian subtitle cue overlaps the silent logo-motion interval.")
    output = root / "parisa-video-e2e.mp4"
    video_duration = audio_duration + 0.5
    run([
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c=0x202040:s=640x360:r=30:d={video_duration:.3f}",
        "-i", str(composite_wav),
        "-itsoffset", str(intro_duration), "-f", "lavfi", "-i",
        "sine=frequency=880:sample_rate=48000:duration=8.04",
        "-i", str(captions),
        "-filter_complex",
        "[1:a]volume=1.0[voice];[2:a]volume=0.35[brand];"
        "[voice][brand]amix=inputs=2:duration=first:dropout_transition=0[a]",
        "-map", "0:v:0", "-map", "[a]", "-map", "3:s:0",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text",
        "-t", f"{video_duration:.3f}", "-movflags", "+faststart", str(output),
    ])
    probe = run([ffmpeg, "-hide_banner", "-i", str(output), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
    metadata = probe.stderr or ""
    if "Video:" not in metadata or "Audio:" not in metadata or "Subtitle:" not in metadata:
        raise RuntimeError("Final MP4 is missing a video, audio, or subtitle stream.")
    if "mov_text" not in metadata:
        raise RuntimeError("Final MP4 does not contain a selectable mov_text subtitle track.")
    if output.stat().st_size < 20_000:
        raise RuntimeError("Final MP4 is unexpectedly small.")
    print(json.dumps({
        "success": True,
        "pipeline": "script-extract -> tiny-ava-v2 Parisa intro/main -> exact logo silence -> FFmpeg MP4 mux",
        "profile": {
            "normalization": os.environ["PARISA_TTS_NORMALIZATION"],
            "speed": os.environ["PARISA_TTS_SPEED"],
            "pitch_shift": os.environ["PARISA_TTS_PITCH_SHIFT"],
            "pitch_range": os.environ["PARISA_TTS_PITCH_RANGE"],
            "speaker_id": 0,
        },
        "intro_tts_seconds": intro_meta["duration_seconds"],
        "main_tts_seconds": main_meta["duration_seconds"],
        "composite_audio": composite,
        "logo_silence_verified": True,
        "final_mp4_bytes": output.stat().st_size,
        "final_mp4_seconds": round(video_duration, 3),
        "video_audio_subtitle_streams": True,
        "subtitle_codec": "mov_text",
        "automatic_persian_srt": True,
        "subtitle_cues": len(subtitle_cues),
        "subtitle_first_cue": subtitle_cues[0],
        "subtitle_last_cue": subtitle_cues[-1],
        "subtitle_logo_interval_clear": True,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
