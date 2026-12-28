"""Strict parsing and validation for generated Oveixshow SEO packages."""
from __future__ import annotations
import json, re
from typing import Any
class SEOValidationError(ValueError):
    pass
def _text(value: Any, field: str, minimum: int, maximum: int) -> str:
    if not isinstance(value, str): raise SEOValidationError(f"{field} must be text")
    result = value.strip()
    if not minimum <= len(result) <= maximum: raise SEOValidationError(f"{field} length invalid")
    return result
def _items(value, field, minimum, maximum, item_max):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum: raise SEOValidationError(f"{field} count invalid")
    out, seen = [], set()
    for item in value:
        item = _text(item, field, 1, item_max)
        if item.casefold() in seen: raise SEOValidationError(f"{field} duplicates")
        seen.add(item.casefold()); out.append(item)
    return out
def _video(value, label, aspect):
    if not isinstance(value, dict): raise SEOValidationError(f"{label} must be object")
    titles = _items(value.get("title_options"), label + ".title_options", 3, 3, 100)
    recommended = _text(value.get("recommended_title"), label + ".recommended_title", 1, 100)
    if recommended not in titles: raise SEOValidationError("recommended_title must match an option")
    desc = _text(value.get("description"), label + ".description", 20, 5000)
    tags = _items(value.get("hashtags"), label + ".hashtags", 3, 8, 55)
    if any(not re.fullmatch(r"#[^\s#]{2,54}", tag) for tag in tags): raise SEOValidationError("hashtags must be single-token")
    keys = _items(value.get("keywords"), label + ".keywords", 5, 15, 80)
    concept = _text(value.get("thumbnail_concept"), label + ".thumbnail_concept", 10, 600)
    prompt = _text(value.get("thumbnail_prompt"), label + ".thumbnail_prompt", 30, 4000)
    return {"title_options": titles, "recommended_title": recommended, "description": desc, "hashtags": tags, "keywords": keys, "thumbnail_concept": concept, "thumbnail_prompt": prompt, "thumbnail_aspect_ratio": aspect}
def validate_seo_package(value, *, require_short=False):
    if not isinstance(value, dict) or "long_video" not in value: raise SEOValidationError("long_video required")
    long_video = _video(value["long_video"], "long_video", "16:9")
    short = value.get("short")
    if require_short and not isinstance(short, dict): raise SEOValidationError("short required for supplied excerpt")
    if not require_short and short not in (None, {}): raise SEOValidationError("short forbidden without supplied excerpt")
    return {"long_video": long_video, "short": _video(short, "short", "9:16") if isinstance(short, dict) else None}
def parse_seo_package(raw, *, require_short=False):
    text = str(raw or "").strip(); fence = chr(96) * 3
    if text.startswith(fence):
        text = re.sub(r"^" + re.escape(fence) + r"(?:json)?\s*", "", text, flags=re.I)
        text = re.sub(r"\s*" + re.escape(fence) + r"$", "", text)
    try: value = json.loads(text)
    except (TypeError, ValueError) as exc: raise SEOValidationError("response is not valid JSON") from exc
    return validate_seo_package(value, require_short=require_short)