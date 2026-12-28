"""Conservative automatic Persian diacritization for Parisa narration."""
from __future__ import annotations
import unicodedata

LEXICON = {
 "سلام":"سَلام", "بچه":"بَچّه", "بچه‌ها":"بَچّه‌ها", "خوش":"خُوش",
 "اومدین":"اومَدین", "اومدید":"اومَدید", "من":"مَن", "پریسا":"پَریسا",
 "هستم":"هَستَم", "امروز":"اِمروز", "قراره":"قَراره", "یه":"یِه",
 "جالب":"جالِب", "دنبال":"دُنْبال", "کنیم":"کُنیم", "پس":"پَس",
 "راحت":"راحَت", "بشینین":"بِشینین", "بشینید":"بِشینید", "آخر":"آخَر",
 "کنارم":"کِنارَم", "بمونین":"بِمونین", "بمونید":"بِمونید", "صبر":"صَبر",
 "کنید":"کُنید", "الان":"اَلان", "ببینین":"بِبینین", "ببینید":"بِبینید",
 "واقعا":"واقِعاً", "واقعاً":"واقِعاً", "غیرمنتظره":"غَیرِمُنتَظِرِه",
 "اولش":"اَوَّلِش", "همه‌چی":"هَمه‌چی", "نظر":"نَظَر", "به":"بِه",
 "نظرتون":"نَظَرِتون", "کدوم":"کُدوم", "بخش":"بَخش", "ماجرا":"ماجَرا",
 "جالب‌تر":"جالِب‌تَر", "برامون":"بَرَامون", "بنویسین":"بِنِویسین",
 "بنویسید":"بِنِویسید", "اگه":"اَگِه", "مدل":"مَدَل", "خوشتون":"خُوشِتون",
 "مراقب":"مُراقِب", "خودتون":"خودِتون", "چطوره":"چِطوره", "حالتون":"حالِتون",
 "بررسی":"بَرِّسی", "نکته":"نُکته", "دقت":"دِقَّت", "جزئیات":"جُزئیّات",
 "نگاه":"نِگاه", "اول":"اَوَّل", "بهتره":"بِهتَرِه", "نتیجه‌گیری":"نَتیجه‌گیری",
 "متفاوت":"مُتِفاوِت", "تصویر":"تَصویر", "نشون":"نِشون", "میدن":"میدَن", "میده":"میدِه", "رو":"رُو", "در":"دَر", "از":"اَز", "هم":"هَم", "که":"کِه", "برای":"بَرای", "آخرش":"آخَرِش"
}

def _is_letter(ch: str) -> bool:
    return unicodedata.category(ch).startswith("L")

def _key(token: str) -> str:
    return "".join(ch for ch in token if unicodedata.category(ch) != "Mn").replace("ي", "ی").replace("ك", "ک")

def auto_diacritize_persian(text: str) -> str:
    """Mark high-confidence lexicon entries; preserve manual marks verbatim."""
    source = unicodedata.normalize("NFC", str(text or ""))
    # Ezafe and object-marker context rules for common spoken narration phrases.
    for raw, marked in (
        ("آخر این", "آخَرِ این"),
        ("آخرِ این", "آخَرِ این"),
        ("آخر ویدیو", "آخَرِ ویدیو"),
        ("آخرِ ویدیو", "آخَرِ ویدیو"),
        ("ویدیو رو", "ویدیو رُو"),
        ("در کنارم", "دَر کِنارَم"),
    ):
        source = source.replace(raw, marked)
    out, token = [], []
    def flush():
        if not token:
            return
        word = "".join(token)
        if any(unicodedata.category(ch) == "Mn" for ch in word):
            out.append(word)
        else:
            out.append(LEXICON.get(_key(word), word))
        token.clear()
    for ch in source:
        if _is_letter(ch) or unicodedata.category(ch) == "Mn" or ch == chr(0x200c):
            token.append(ch)
        else:
            flush()
            out.append(ch)
    flush()
    return "".join(out)
