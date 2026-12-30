"""Optional ElevenLabs Persian TTS adapter for the isolated staging worker.

Uses the official HTTPS Text-to-Speech endpoint, writes mono PCM WAV locally,
and never logs API keys, request headers, narration text, or response bodies.
"""
from __future__ import annotations

import os
import re
import time
import wave
from pathlib import Path

import httpx

SAMPLE_RATE = 24000
MAX_CHARS = 4800
SAFE_PROVIDER_CODES = {
    "insufficient_credits", "payment_required", "subscription_required",
    "feature_not_available", "model_access_denied", "voice_access_denied",
    "invalid_api_key", "missing_api_key", "invalid_request",
    "validation_error", "rate_limit_exceeded", "concurrent_limit_exceeded",
    "system_busy", "forbidden",
}


def _chunks(text: str) -> list[str]:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if not value:
        raise ValueError("Narration text is empty.")
    if len(value) > 12000:
        raise ValueError("Narration exceeds 12,000 characters.")
    if not re.search(r"[\u0600-\u06ff]", value):
        raise ValueError("Narration must contain Persian text.")
    if re.search(r"[A-Za-z]", value):
        raise ValueError("Latin words are not enabled; write brand names phonetically in Persian.")
    sentences = re.split(r'(?<=[.!؟?…])\s+|(?<=[.!؟?…]["\')\]»])\s+', value)
    result: list[str] = []
    current = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(sentence) > MAX_CHARS:
            raise ValueError("A single narration sentence exceeds the ElevenLabs request limit.")
        candidate = (current + " " + sentence).strip()
        if len(candidate) > MAX_CHARS and current:
            result.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        result.append(current)
    return result


def _safe_provider_code(response: httpx.Response) -> str | None:
    """Extract only a documented, allowlisted error code; never expose provider text."""
    try:
        payload = response.json()
        detail = payload.get("detail", {}) if isinstance(payload, dict) else {}
        if isinstance(detail, dict):
            for candidate in (detail.get("code"), detail.get("type")):
                if isinstance(candidate, str) and candidate in SAFE_PROVIDER_CODES:
                    return candidate
    except Exception:
        pass
    return None


def generate_parisa_narration(text: str, output_path: str | Path, voice_id_override: str | None = None, voice_name: str = "Jessica") -> dict:
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    voice_id = str(voice_id_override or os.environ.get("ELEVENLABS_VOICE_ID", "")).strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not configured.")
    if not voice_id:
        raise RuntimeError("ELEVENLABS_VOICE_ID is not configured.")
    model_id = os.environ.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2").strip()
    if model_id not in {"eleven_multilingual_v2", "eleven_v3"}:
        raise ValueError("Unsupported ElevenLabs model for this adapter.")
    stability = float(os.environ.get("ELEVENLABS_STABILITY", "0.48"))
    similarity = float(os.environ.get("ELEVENLABS_SIMILARITY_BOOST", "0.78"))
    style = float(os.environ.get("ELEVENLABS_STYLE", "0.18"))
    if not all(0.0 <= x <= 1.0 for x in (stability, similarity, style)):
        raise ValueError("ElevenLabs voice settings must be between 0 and 1.")

    chunks = _chunks(text)
    audio_parts: list[bytes] = []
    caption_chunks: list[dict] = []
    started = time.perf_counter()
    endpoint = "https://api.elevenlabs.io/v1/text-to-speech/" + voice_id
    headers = {"xi-api-key": api_key, "Accept": "audio/pcm", "Content-Type": "application/json"}
    timeout = httpx.Timeout(120.0, connect=15.0)
    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        for index, chunk in enumerate(chunks):
            response = client.post(
                endpoint + "?output_format=pcm_24000",
                headers=headers,
                json={
                    "text": chunk,
                    "model_id": model_id,
                    "voice_settings": {
                        "stability": stability,
                        "similarity_boost": similarity,
                        "style": style,
                        "use_speaker_boost": True,
                    },
                    "apply_text_normalization": "auto",
                },
            )
            if response.status_code != 200:
                code = _safe_provider_code(response)
                if code:
                    error_type = type("ElevenLabs_" + code, (RuntimeError,), {})
                    raise error_type(f"ElevenLabs request rejected (HTTP {response.status_code}, chunk {index + 1}).")
                raise RuntimeError(f"ElevenLabs TTS request failed (HTTP {response.status_code}, chunk {index + 1}).")
            raw = response.content
            if len(raw) < 4800 or len(raw) % 2:
                raise RuntimeError("ElevenLabs returned invalid or empty 24 kHz PCM audio.")
            audio_parts.append(raw)
            duration = len(raw) / (SAMPLE_RATE * 2)
            caption_chunks.append({
                "text": chunk,
                "duration_seconds": round(duration, 6),
                "gap_after_seconds": 0.10,
            })

    caption_chunks[-1]["gap_after_seconds"] = 0.0
    gap = b"\x00\x00" * round(SAMPLE_RATE * 0.10)
    pcm = gap.join(audio_parts)
    duration = len(pcm) / (SAMPLE_RATE * 2)
    if not 0.5 <= duration <= 3600:
        raise RuntimeError("Generated ElevenLabs narration duration is outside accepted range.")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm)
    if not output.is_file() or output.stat().st_size < 1024:
        output.unlink(missing_ok=True)
        raise RuntimeError("Generated ElevenLabs WAV failed file validation.")

    elapsed = time.perf_counter() - started
    return {
        "success": True,
        "file_path": str(output),
        "file_size": output.stat().st_size,
        "sample_rate": SAMPLE_RATE,
        "channels": 1,
        "duration_seconds": round(duration, 3),
        "speaker_id": voice_id,
        "voice": str(voice_name)[:80],
        "engine": "elevenlabs-" + model_id,
        "total_seconds": round(elapsed, 3),
        "real_time_factor": round(duration / max(elapsed, 1e-6), 2),
        "phoneme_chunks": len(audio_parts),
        "sentence_gap_seconds": 0.10,
        "caption_chunks": caption_chunks,
        "normalization_mode": "elevenlabs",
        "attribution": "Generated with ElevenLabs Text to Speech",
        "model_license": "ElevenLabs service terms",
    }
