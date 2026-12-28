"""Rights-gated background music validation and FFmpeg mix planning."""
from __future__ import annotations

from datetime import date
from urllib.parse import urlparse

ALLOWED_LICENSES = {"owner_created", "commissioned", "cc0", "cc_by", "commercial_license"}


def validate_music_rights(
    *, license_type: str, evidence_reference: str, source_url: str = "",
    monetized_youtube: bool = False, territory: str = "", expires_on: str = "",
    attribution_text: str = "", rights_confirmed: bool = False,
) -> dict:
    """Require an explicit owner attestation and traceable evidence before use."""
    kind = str(license_type or "").strip().lower()
    evidence = str(evidence_reference or "").strip()
    url = str(source_url or "").strip()
    territory_value = str(territory or "").strip()
    attribution = str(attribution_text or "").strip()
    if kind not in ALLOWED_LICENSES:
        raise ValueError("Unsupported license type.")
    if rights_confirmed is not True or monetized_youtube is not True:
        raise ValueError("Commercial/monetized YouTube synchronization rights must be explicitly confirmed.")
    if len(evidence) < 8 or len(evidence) > 1000:
        raise ValueError("Provide a traceable license/evidence reference (8–1000 characters).")
    if url:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Source URL must use HTTPS.")
    if not territory_value or len(territory_value) > 120:
        raise ValueError("Specify the territory covered by the license.")
    expiry = None
    if expires_on:
        try:
            expiry = date.fromisoformat(str(expires_on)).isoformat()
        except ValueError as exc:
            raise ValueError("Expiry date must use YYYY-MM-DD.") from exc
        if date.fromisoformat(expiry) < date.today():
            raise ValueError("The supplied music license has expired.")
    if kind == "cc_by" and len(attribution) < 8:
        raise ValueError("CC BY music requires the exact attribution text.")
    return {
        "license_type": kind, "evidence_reference": evidence, "source_url": url,
        "monetized_youtube": True, "territory": territory_value,
        "expires_on": expiry, "attribution_text": attribution,
    }


def build_ducked_music_filter(music_input_index: int, *, include_brand_audio: bool) -> str:
    """Mix low-level music and automatically duck it under Parisa's narration."""
    if isinstance(music_input_index, bool) or int(music_input_index) < 2:
        raise ValueError("Music input index must be at least 2.")
    music = (
        f"[{int(music_input_index)}:a:0]highpass=f=60,lowpass=f=16000,"
        "volume=0.10[music];"
        "[music][1:a:0]sidechaincompress=threshold=0.025:ratio=10:"
        "attack=20:release=500[ducked];"
    )
    if include_brand_audio:
        return (
            "[0:a:0]volume=0.35[brand];[1:a:0]volume=1.0[voice];"
            + music
            + "[brand][voice][ducked]amix=inputs=3:duration=first:"
              "dropout_transition=0,alimiter=limit=0.95[mixed]"
        )
    return (
        "[1:a:0]volume=1.0[voice];" + music
        + "[voice][ducked]amix=inputs=2:duration=first:"
          "dropout_transition=0,alimiter=limit=0.95[mixed]"
    )
