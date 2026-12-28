"""Local, API-free Persian TTS adapter for Parisa.
Uses sherpa-onnx Matcha-TTS and a paired Vocos vocoder. Model artifacts are supplied by the operator.
"""
from __future__ import annotations
import argparse, json, os, re, sys
from pathlib import Path

def _required_file(root: Path, env_name: str, default_name: str) -> Path:
    configured = os.environ.get(env_name, "").strip()
    path = Path(configured) if configured else root / default_name
    if not path.is_file() or path.stat().st_size <= 0:
        raise FileNotFoundError(f"Required TTS asset is missing: {env_name} ({path.name})")
    return path

def validate_persian_text(text: str) -> str:
    value = re.sub(r"\\s+", " ", str(text or "")).strip()
    if not value:
        raise ValueError("Narration text is empty.")
    if len(value) > 12000:
        raise ValueError("Narration text exceeds the 12,000-character safety limit.")
    if not re.search(r"[\\u0600-\\u06FF]", value):
        raise ValueError("Narration must contain Persian/Arabic-script text.")
    return value

def generate_parisa_narration(text: str, output_path: str | Path, model_dir: str | Path | None = None) -> dict:
    text = validate_persian_text(text)
    configured_root = model_dir or os.environ.get("PARISA_TTS_MODEL_DIR", "")
    if not configured_root:
        raise RuntimeError("PARISA_TTS_MODEL_DIR must point to a provisioned local model directory.")
    root = Path(configured_root).expanduser()
    if not root.is_dir():
        raise RuntimeError("PARISA_TTS_MODEL_DIR does not exist or is not a directory.")
    acoustic = _required_file(root, "PARISA_TTS_ACOUSTIC_MODEL", "acoustic-model.onnx")
    vocoder = _required_file(root, "PARISA_TTS_VOCODER", "vocoder.onnx")
    tokens = _required_file(root, "PARISA_TTS_TOKENS", "tokens.txt")
    espeak_data = Path(os.environ.get("PARISA_TTS_ESPEAK_DATA", str(root / "espeak-ng-data"))).expanduser()
    if not espeak_data.is_dir():
        raise FileNotFoundError("PARISA_TTS_ESPEAK_DATA must point to the model's espeak-ng data directory.")
    try:
        import sherpa_onnx
        import soundfile as sf
    except ImportError as exc:
        raise RuntimeError("Install requirements-tts.txt on the dedicated media worker.") from exc
    threads = max(1, min(8, int(os.environ.get("PARISA_TTS_THREADS", "2"))))
    speed = float(os.environ.get("PARISA_TTS_SPEED", "1.0"))
    if not 0.75 <= speed <= 1.25:
        raise ValueError("PARISA_TTS_SPEED must be between 0.75 and 1.25.")
    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            matcha=sherpa_onnx.OfflineTtsMatchaModelConfig(
                acoustic_model=str(acoustic), vocoder=str(vocoder), tokens=str(tokens),
                data_dir=str(espeak_data),
                noise_scale=float(os.environ.get("PARISA_TTS_NOISE_SCALE", "1.0")),
                length_scale=float(os.environ.get("PARISA_TTS_LENGTH_SCALE", "1.0")),
            ), num_threads=threads,
        )
    )
    tts = sherpa_onnx.OfflineTts(config)
    speaker_id = int(os.environ.get("PARISA_TTS_SPEAKER_ID", "0"))
    if speaker_id < 0 or speaker_id >= max(1, int(tts.num_speakers)):
        raise ValueError("PARISA_TTS_SPEAKER_ID is outside the model's speaker range.")
    audio = tts.generate(text, sid=speaker_id, speed=speed)
    samples = getattr(audio, "samples", None)
    sample_rate = int(getattr(audio, "sample_rate", 0) or 0)
    if samples is None or sample_rate < 8000 or len(samples) == 0:
        raise RuntimeError("TTS returned empty or invalid audio.")
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output), samples, sample_rate, subtype="PCM_16")
    if not output.is_file() or output.stat().st_size < 1024:
        raise RuntimeError("Generated WAV failed the minimum-size check.")
    duration = len(samples) / sample_rate
    if duration < 0.5 or duration > 3600:
        output.unlink(missing_ok=True)
        raise RuntimeError("Generated narration duration is outside the accepted range.")
    return {"success": True, "file_path": str(output), "file_size": output.stat().st_size,
            "sample_rate": sample_rate, "channels": 1, "duration_seconds": round(duration, 3),
            "speaker_id": speaker_id, "engine": "sherpa-onnx-matcha",
            "voice_identity": "configured-local-model-speaker"}

def main() -> int:
    parser = argparse.ArgumentParser(description="Generate local Persian Parisa narration")
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--model-dir")
    args = parser.parse_args()
    try:
        result = generate_parisa_narration(args.text, args.output, args.model_dir)
    except Exception as exc:
        print(json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
