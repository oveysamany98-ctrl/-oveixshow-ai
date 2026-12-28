"""Extract only the spoken Persian script section from a saved Oveixshow package."""
from __future__ import annotations

import re


_START = re.compile(
    r"(?im)^\s*(?:#{1,6}\s*)?(?:4[.)]\s*)?"
    r"(?:Full Persian spoken script|متن کامل گفتاری فارسی|متن گفتاری کامل|اسکریپت گفتاری)"
    r"[^\n]*$"
)
_END = re.compile(
    r"(?im)^\s*(?:#{1,6}\s*)?(?:5[.)]\s*)?"
    r"(?:COMPLETE scene-by-scene storyboard|استوری.?بورد کامل|سناریوی صحنه به صحنه)"
    r"[^\n]*$"
)


class ParisaScriptExtractionError(ValueError):
    """Raised when a saved package does not contain a clean spoken-script section."""


def extract_spoken_persian_script(package_text: str) -> str:
    """Return the full spoken-script section, excluding storyboard and visual prompts."""
    source = str(package_text or "").replace("\r\n", "\n").replace("\r", "\n")
    start = _START.search(source)
    if not start:
        raise ParisaScriptExtractionError(
            "The linked script has no clearly labelled full spoken-script section. "
            "Regenerate or revise the script package before rendering."
        )
    end = _END.search(source, start.end())
    if not end:
        marker = re.search(r"(?im)^\s*\[STORYBOARD_BEGIN\]\s*$", source[start.end():])
        end_at = start.end() + marker.start() if marker else -1
    else:
        end_at = end.start()
    if end_at < 0:
        raise ParisaScriptExtractionError(
            "The spoken-script section has no storyboard boundary; refusing to narrate visual prompts."
        )
    spoken = source[start.end():end_at].strip()
    spoken = re.sub(r"(?m)^\s*[-*_]{3,}\s*$", "", spoken)
    spoken = re.sub(r"(?m)^\s*#{1,6}\s*", "", spoken)
    spoken = re.sub(r"\n{3,}", "\n\n", spoken).strip()
    if len(spoken) < 100:
        raise ParisaScriptExtractionError("The extracted spoken script is too short for a long-form narration.")
    if len(spoken) > 12000:
        raise ParisaScriptExtractionError(
            f"The spoken script is {len(spoken)} characters; the selected tiny-ava profile supports at most 12,000."
        )
    return spoken
