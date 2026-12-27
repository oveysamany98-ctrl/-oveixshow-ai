"""Read-only YouTube discovery helpers using the official YouTube Data API v3.

No video downloading or copying is performed here. The module only reads public
metadata and statistics for trend discovery and creator/channel inspiration.
"""
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, parse_qs

import httpx

YOUTUBE_API = "https://www.googleapis.com/youtube/v3"


class YouTubeConfigError(RuntimeError):
    pass


class YouTubeAPIError(RuntimeError):
    pass


def get_youtube_api_key():
    return (os.environ.get("YOUTUBE_API_KEY") or "").strip()


def require_api_key():
    key = get_youtube_api_key()
    if not key:
        raise YouTubeConfigError("YOUTUBE_API_KEY is not configured.")
    return key


async def _get(endpoint, params):
    key = require_api_key()
    query = dict(params)
    query["key"] = key
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(f"{YOUTUBE_API}/{endpoint}", params=query)
    if response.status_code >= 400:
        try:
            payload = response.json()
            reason = payload.get("error", {}).get("errors", [{}])[0].get("reason")
        except Exception:
            reason = None
        raise YouTubeAPIError(f"YouTube API request failed ({response.status_code}, {reason or 'api_error'}).")
    payload = response.json()
    return payload.get("items", [])


def parse_video_id(value):
    value = (value or "").strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value
    try:
        parsed = urlparse(value)
        host = parsed.netloc.lower().removeprefix("www.")
        if host in {"youtu.be", "m.youtube.com", "youtube.com"}:
            if host == "youtu.be":
                candidate = parsed.path.strip("/").split("/")[0]
            elif parsed.path == "/watch":
                candidate = parse_qs(parsed.query).get("v", [""])[0]
            else:
                parts = [part for part in parsed.path.split("/") if part]
                candidate = parts[1] if len(parts) > 1 and parts[0] in {"shorts", "live", "embed"} else ""
            return candidate if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate) else None
    except Exception:
        pass
    return None


def parse_channel_id_or_handle(value):
    value = (value or "").strip()
    if re.fullmatch(r"UC[A-Za-z0-9_-]{22}", value):
        return ("id", value)
    channel_url = re.search(r"youtube\\.com/channel/(UC[A-Za-z0-9_-]{22})", value)
    if channel_url:
        return ("id", channel_url.group(1))
    match = re.search(r"(?:youtube\.com/)?@([A-Za-z0-9_.-]+)", value)
    if match:
        return ("handle", match.group(1))
    return ("query", value.lstrip("@")) if value else None


def _format_video(item):
    snippet = item.get("snippet") or {}
    stats = item.get("statistics") or {}
    content = item.get("contentDetails") or {}
    published = snippet.get("publishedAt")
    views = int(stats.get("viewCount") or 0)
    likes = int(stats.get("likeCount") or 0)
    age_hours = 24.0
    if published:
        try:
            age_hours = max(1.0, (datetime.now(timezone.utc) - datetime.fromisoformat(published.replace("Z", "+00:00"))).total_seconds() / 3600)
        except ValueError:
            pass
    return {
        "video_id": item.get("id"),
        "title": snippet.get("title", ""),
        "channel_title": snippet.get("channelTitle", ""),
        "channel_id": snippet.get("channelId", ""),
        "published_at": published,
        "views": views,
        "likes": likes,
        "views_per_hour": round(views / age_hours, 1),
        "duration": content.get("duration"),
        "url": "https://www.youtube.com/watch?v=" + str(item.get("id", "")),
        "thumbnail": (snippet.get("thumbnails") or {}).get("medium", {}).get("url"),
    }


async def _hydrate_videos(video_ids):
    if not video_ids:
        return []
    items = await _get("videos", {
        "part": "snippet,statistics,contentDetails",
        "id": ",".join(video_ids[:50]),
        "maxResults": min(50, len(video_ids)),
    })
    return [_format_video(item) for item in items]


async def get_trending_videos(region="TR", category_id=None, limit=10):
    params = {
        "part": "snippet,statistics,contentDetails",
        "chart": "mostPopular",
        "regionCode": region.upper(),
        "maxResults": max(1, min(int(limit), 50)),
    }
    if category_id:
        params["videoCategoryId"] = str(category_id)
    items = await _get("videos", params)
    videos = [_format_video(item) for item in items]
    return sorted(videos, key=lambda video: (video["views_per_hour"], video["views"]), reverse=True)


async def search_videos(query, region="TR", order="viewCount", limit=10, days=None):
    params = {
        "part": "snippet",
        "q": query[:180],
        "type": "video",
        "order": order if order in {"date", "viewCount", "relevance", "rating"} else "viewCount",
        "regionCode": region.upper(),
        "maxResults": max(1, min(int(limit), 25)),
    }
    if days:
        params["publishedAfter"] = (datetime.now(timezone.utc) - timedelta(days=max(1, min(int(days), 3650)))).isoformat().replace("+00:00", "Z")
    items = await _get("search", params)
    ids = [item.get("id", {}).get("videoId") for item in items if item.get("id", {}).get("videoId")]
    return await _hydrate_videos(ids)


async def resolve_video(value):
    video_id = parse_video_id(value)
    if not video_id:
        raise ValueError("لینک ویدیوی یوتیوب یا شناسه آن معتبر نیست.")
    videos = await _hydrate_videos([video_id])
    if not videos:
        raise ValueError("ویدیوی عمومی پیدا نشد یا قابل دسترسی نیست.")
    return videos[0]


async def search_channels(query, limit=8):
    """Search public channels and return selectable, hydrated channel summaries."""
    query = (query or "").strip()
    if not query:
        return []
    matches = await _get("search", {
        "part": "snippet",
        "type": "channel",
        "q": query[:180],
        "maxResults": max(1, min(int(limit), 25)),
    })
    channel_ids = [
        item.get("id", {}).get("channelId")
        for item in matches
        if item.get("id", {}).get("channelId")
    ]
    if not channel_ids:
        return []
    channels = await _get("channels", {
        "part": "snippet,statistics,contentDetails",
        "id": ",".join(channel_ids[:50]),
    })
    by_id = {channel.get("id"): channel for channel in channels}
    ordered = [by_id[channel_id] for channel_id in channel_ids if channel_id in by_id]
    results = []
    for channel in ordered:
        snippet = channel.get("snippet") or {}
        stats = channel.get("statistics") or {}
        results.append({
            "channel_id": channel.get("id"),
            "title": snippet.get("title", ""),
            "description": snippet.get("description", "")[:1000],
            "subscribers": int(stats.get("subscriberCount") or 0),
            "video_count": int(stats.get("videoCount") or 0),
            "views": int(stats.get("viewCount") or 0),
            "uploads_playlist": (channel.get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads"),
            "url": "https://www.youtube.com/channel/" + str(channel.get("id", "")),
        })
    return results


async def resolve_channel(value):
    parsed = parse_channel_id_or_handle(value)
    if not parsed:
        raise ValueError("لینک یا نام کانال معتبر نیست.")
    kind, identity = parsed
    if kind == "id":
        params = {"part": "snippet,statistics,contentDetails", "id": identity}
    elif kind == "handle":
        params = {"part": "snippet,statistics,contentDetails", "forHandle": identity}
    else:
        matches = await _get("search", {"part": "snippet", "type": "channel", "q": identity, "maxResults": 5})
        if not matches:
            raise ValueError("کانالی با این نام پیدا نشد.")
        channel_id = matches[0].get("id", {}).get("channelId")
        params = {"part": "snippet,statistics,contentDetails", "id": channel_id}
    channels = await _get("channels", params)
    if not channels:
        raise ValueError("کانال عمومی پیدا نشد.")
    channel = channels[0]
    snippet = channel.get("snippet") or {}
    stats = channel.get("statistics") or {}
    uploads = (channel.get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads")
    return {
        "channel_id": channel.get("id"),
        "title": snippet.get("title", ""),
        "description": snippet.get("description", "")[:1500],
        "subscribers": int(stats.get("subscriberCount") or 0),
        "video_count": int(stats.get("videoCount") or 0),
        "views": int(stats.get("viewCount") or 0),
        "uploads_playlist": uploads,
        "url": "https://www.youtube.com/channel/" + str(channel.get("id", "")),
    }


async def get_channel_recent_videos(channel, limit=10):
    playlist_id = channel.get("uploads_playlist")
    if not playlist_id:
        return []
    items = await _get("playlistItems", {
        "part": "snippet,contentDetails",
        "playlistId": playlist_id,
        "maxResults": max(1, min(int(limit), 25)),
    })
    ids = [item.get("contentDetails", {}).get("videoId") for item in items]
    return await _hydrate_videos([value for value in ids if value])
