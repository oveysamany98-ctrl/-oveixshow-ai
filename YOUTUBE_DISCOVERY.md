# YouTube discovery and inspiration

The first implementation slice adds a read-only client for the official YouTube Data API v3.

## Capabilities in this slice

- Read the YouTube most-popular chart for a selected region (default planned region: Turkey).
- Search public videos by keyword and sort by date, relevance, or view count.
- Resolve a public video URL/ID and retrieve its title, channel, publication date, duration, views, and likes.
- Resolve a public channel ID, @handle, or name and retrieve public channel statistics plus its recent uploads.
- Estimate recent view velocity from public view counts and publication time. This is a heuristic, not an official YouTube viral score.

## Configuration

Set the Render environment variable YOUTUBE_API_KEY to a Google Cloud API key with YouTube Data API v3 enabled. Keep the value in Render's secret environment settings; never commit it or send it in Telegram.

The client fails closed with a clear configuration error when the key is missing. It does not scrape YouTube pages, download creator videos, or copy source footage.

## Planned Telegram workflow

1. Browse popular YouTube videos by region/category.
2. Search for a topic and inspect matching videos.
3. Choose one video or a channel as an inspiration reference.
4. Upload the user's own short clips through Telegram and order them.
5. Select a format such as try not to laugh, reaction, review, or explainer.
6. Generate an original Persian script and a distinct virtual-host performance plan; render only with media the user owns, has permission to use, or that is otherwise licensed for the intended use.

The current PR implements the API client and parser tests only. Telegram browsing/selection UI, persistent reference records, clip grouping, channel-style analysis, virtual-host reaction generation, and final AI editing are separate follow-up implementation steps and are not claimed as live yet.

## Quota notes

YouTube Data API quota costs vary by endpoint. search.list is comparatively expensive, so trend chart browsing should use videos.list with chart=mostPopular where available, while keyword searches should be used deliberately and cached. The system should not poll search endpoints continuously.
