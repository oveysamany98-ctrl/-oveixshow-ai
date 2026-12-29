"""Build the Parisa narration timeline around the fixed 8.04-second brand motion."""
from __future__ import annotations

import math
from pathlib import Path


def compose_parisa_narration(
    intro_wav: str | Path,
    main_wav: str | Path,
    intro_duration_seconds: float,
    output_wav: str | Path,
    *,
    logo_duration_seconds: float = 8.04,
    sample_rate: int = 24000,
    intro_overrun_tolerance_seconds: float = 0.20,
) -> dict:
    """Pad the spoken intro to its EDL clip, reserve logo silence, then append main narration."""
    import numpy as np
    import soundfile as sf

    intro_duration = float(intro_duration_seconds)
    logo_duration = float(logo_duration_seconds)
    if not math.isfinite(intro_duration) or not 1.0 <= intro_duration <= 30.0:
        raise ValueError("Parisa intro clip duration must be between 1 and 30 seconds.")
    if not math.isfinite(logo_duration) or not 7.9 <= logo_duration <= 8.2:
        raise ValueError("The approved logo-motion duration must be approximately 8.04 seconds.")

    intro, intro_rate = sf.read(str(intro_wav), dtype="float32")
    main, main_rate = sf.read(str(main_wav), dtype="float32")
    if intro_rate != sample_rate or main_rate != sample_rate:
        raise ValueError("Parisa intro and main narration must use the configured sample rate.")
    if intro.ndim != 1 or main.ndim != 1 or not len(intro) or not len(main):
        raise ValueError("Parisa intro and main narration must be non-empty mono WAV files.")
    if not np.isfinite(intro).all() or not np.isfinite(main).all():
        raise ValueError("Parisa narration contains non-finite audio samples.")

    target_samples = round(intro_duration * sample_rate)
    tolerance_samples = round(float(intro_overrun_tolerance_seconds) * sample_rate)
    if len(intro) > target_samples + tolerance_samples:
        raise ValueError(
            "The generated spoken intro is longer than the selected Parisa intro clip. "
            "Shorten the spoken intro or use a longer intro clip."
        )
    intro = intro[:target_samples]
    if len(intro) < target_samples:
        intro = np.pad(intro, (0, target_samples - len(intro)))

    logo_silence = np.zeros(round(logo_duration * sample_rate), dtype=np.float32)
    combined = np.concatenate((intro, logo_silence, main)).astype(np.float32, copy=False)
    output = Path(output_wav)
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output), combined, sample_rate, subtype="PCM_16")
    info = sf.info(str(output))
    if info.samplerate != sample_rate or info.channels != 1:
        raise RuntimeError("Composed Parisa narration failed WAV format validation.")
    return {
        "file_path": str(output),
        "sample_rate": sample_rate,
        "channels": 1,
        "duration_seconds": round(info.duration, 3),
        "intro_duration_seconds": round(intro_duration, 3),
        "logo_silence_seconds": round(len(logo_silence) / sample_rate, 3),
        "main_narration_seconds": round(len(main) / sample_rate, 3),
        "file_size": output.stat().st_size,
    }
