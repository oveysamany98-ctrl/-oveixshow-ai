"""Extract only the spoken Persian script section from a saved Oveixshow package."""
from __future__ import annotations

import re

from parisa_persian_diacritics import auto_diacritize_persian


_START = re.compile(
    r"(?im)^\s*(?:#{1,6}\s*)?(?:\*{1,2}\s*)?(?:4[.)]\s*)?(?:\*{1,2}\s*)?"
    r"(?:Full Persian spoken script|متن کامل گفتاری فارسی|متن گفتاری کامل|اسکریپت گفتاری)"
    r"[^\n]*$"
)
_END = re.compile(
    r"(?im)^\s*(?:#{1,6}\s*)?(?:\*{1,2}\s*)?(?:5[.)]\s*)?(?:\*{1,2}\s*)?"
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
    # Apply conservative pronunciation hints before splitting and TTS.
    spoken = auto_diacritize_persian(spoken)
    if len(spoken) < 100:
        raise ParisaScriptExtractionError("The extracted spoken script is too short for a long-form narration.")
    if len(spoken) > 12000:
        raise ParisaScriptExtractionError(
            f"The spoken script is {len(spoken)} characters; the selected tiny-ava profile supports at most 12,000."
        )
    return spoken


INTRO_BEGIN = "[[PARISA_INTRO_BEGIN]]"
INTRO_END = "[[PARISA_INTRO_END]]"
MAIN_BEGIN = "[[PARISA_MAIN_BEGIN]]"


def split_spoken_persian_script(spoken_text: str) -> tuple[str, str]:
    """Split spoken copy into pre-logo Parisa intro and post-logo main narration.

    New scripts use explicit markers. Older packages fall back to the first
    paragraph as the intro and the remaining paragraphs as the main narration.
    """
    text = str(spoken_text or "").strip()
    if INTRO_BEGIN in text or INTRO_END in text or MAIN_BEGIN in text:
        if not all(marker in text for marker in (INTRO_BEGIN, INTRO_END, MAIN_BEGIN)):
            raise ParisaScriptExtractionError("The spoken script has incomplete Parisa intro/main markers.")
        intro_start = text.index(INTRO_BEGIN) + len(INTRO_BEGIN)
        intro_end = text.index(INTRO_END, intro_start)
        main_start = text.index(MAIN_BEGIN, intro_end) + len(MAIN_BEGIN)
        intro = text[intro_start:intro_end].strip()
        main = text[main_start:].strip()
    else:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        if len(paragraphs) < 2:
            raise ParisaScriptExtractionError(
                "The spoken script must separate the short Parisa introduction from the main narration."
            )
        intro, main = paragraphs[0], "\n\n".join(paragraphs[1:])
    intro = re.sub(r"(?m)^\s*(?:مقدمه|معرفی پریسا)\s*[:：-]\s*", "", intro).strip()
    main = re.sub(r"(?m)^\s*(?:بدنه|محتوای اصلی|ادامه متن)\s*[:：-]\s*", "", main).strip()
    if len(intro) < 12 or len(main) < 40:
        raise ParisaScriptExtractionError("The Parisa intro or main narration is too short.")
    if len(intro) + len(main) > 12000:
        raise ParisaScriptExtractionError("The complete spoken script exceeds the 12,000-character TTS limit.")
    return intro, main
