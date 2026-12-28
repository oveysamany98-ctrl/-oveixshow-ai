# YouTube discovery and inspiration

This feature uses the read-only official YouTube Data API v3 and a Persian Telegram workflow.

## Implemented

- Browse YouTube's regional `mostPopular` chart for Turkey.
- Search public videos by keyword, ordered by view count and limited to recent uploads.
- Show title, channel, views, publication date, duration, and an estimated views-per-hour heuristic.
- Select a search/chart result with a Telegram inline button and persist it as an inspiration reference in PostgreSQL.
- Save a direct video reference with `ویدیو: <YouTube link>`.
- Save a channel reference with `کانال: <channel URL, @handle, or name>`; ambiguous names show selectable channel results, and the chosen channel's recent public uploads are displayed.
- List saved references with the Telegram button **منابع الهام ذخیره‌شده** or `/youtube_sources`.

## Important chart limitation

The API's `videos.list(chart=mostPopular)` endpoint is not a universal all-category Trending feed. Since YouTube's 2025 chart change, it focuses on Trending Music, Movies, and Gaming charts. Use keyword search for other niches and treat chart results as a limited discovery source, not a complete viral ranking. Views-per-hour is a rough estimate from total views and age, not a measured real-time growth rate or official YouTube viral score.

## Configuration

Set `YOUTUBE_API_KEY` in the Render service's secret environment settings, with YouTube Data API v3 enabled. Never send the key in Telegram or commit it to Git.

The client fails closed with a clear message when the key is missing. It does not scrape YouTube pages or download third-party videos.

## Telegram workflow

1. Use Persian inline buttons for every menu, selection, analysis, and navigation action; the user never needs to type slash commands.
2. Tap **جستجوی یوتیوب** and send the requested topic as ordinary text (for example: `چالش خنده‌دار`).
3. Tap a result to save it as a source, or send a direct video/channel link or name when the bot requests one.
4. Open **منابع الهام ذخیره‌شده** and tap the analysis button beside a source; IDs and internal routes are handled by the bot.
5. YouTube result keyboards provide inline navigation to trends, another search, saved sources, and the main menu.
6. Future stages will analyze source structure/style, accept and group the user's own clips, generate an original Persian reaction/try-not-to-laugh/review script, and send the result to a real editing pipeline.
## Quota and caching

Google currently documents a separate daily quota bucket for `search.list` and a default 100 calls/day for that method; most other read/list methods typically cost one unit in the shared quota pool. Avoid repeated polling and cache recent discovery results. Consult the current Google quota page before scaling usage.

## Not yet implemented


- Durable grouping/order of multiple user-uploaded clips into a single reaction job.
- Metadata-based creator/channel pattern analysis is available through `/analyze_source <ID>` and its report is saved in PostgreSQL. It summarizes recent public titles, durations, view/like counts, and upload intervals. The canonical virtual-host continuity spec is injected into live researcher and video-producer agent instructions, with regression tests.
- Deeper video-level analysis of editing rhythm, camera language, spoken delivery, humor timing, and scene structure, plus automatic source-to-original-script generation, remain future work.
- Final AI video editing and rendering pipeline. The current server still reports that the production engine is not connected.
- Voice identity provider and fixed voice ID for the virtual host. The voice lock is specified, but a persistent provider/voice ID has not been configured.
