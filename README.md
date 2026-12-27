# Oveixshow AI Production System

Cloud-hosted production coordinator for the Oveixshow YouTube channel. The owner operates it from a phone; Telegram is the intake and status channel.

## Daily content policy

- 2–3 long-form videos per day, target duration 10–15 minutes.
- Exactly 2 Shorts per day.
- Each Short must be extracted from a different approved long-form video.
- Never publish without explicit owner approval.
- Never claim a video or output exists unless it has actually been generated and verified.

## Current architecture

- Python MCP server hosted on Render.
- PostgreSQL (Neon) stores usage accounting, scripts, Telegram ownership, upload tokens, media metadata, production jobs, and job history.
- Gemini-backed Persian script generation with daily request accounting; researcher instructions require a visual-continuity sheet and copy-ready, scene-by-scene Google Flow prompts (English generation text, Persian guidance).
- Private Telegram webhook for owner-only commands and media intake.
- Private Backblaze B2 bucket for durable source media.
- Production instructions live under `agents/`.

## Implemented

- Daily Gemini request accounting and script-run limits.
- Research/script generation and saved-script retrieval.
- System status and daily production report tools.
- Telegram owner claim and private webhook authentication.
- Phone-friendly, one-time browser upload links for files up to 2 GiB.
- Direct persistence of small Telegram uploads to B2.
- Media metadata registration and automatic creation of a production queue job.
- Controlled job stages with transition validation and event history.
- Telegram commands: `/help`, `/upload`, `/status`, `/jobs`, `/report`, `/create <topic>`, `/scripts`, `/script <id>`, `/media`, `/assemble <media_ids>`, and `/mux <video_id> <narration_id> [subtitle_id]` (phone-first media intake and rough-cut/narration assembly).
- MCP tools: `list_incoming_media`, `list_production_jobs`, `update_production_job`, `assemble_video_from_media` (silent visual MP4 rough cut), and `mux_narration_and_subtitles` (adds a narration track and optional selectable SRT subtitle track to an assembled MP4; no background music). Telegram also exposes these two assembly operations through `/assemble` and `/mux`; requests are persisted in a PostgreSQL-backed worker queue and can be inspected with `/queue`.
- Backblaze B2 setup guide: [B2_SETUP.md](B2_SETUP.md).

## Not implemented yet

- Burned-in subtitle styling, background music mixing, automated narration generation, and publish-ready final export. `mux_narration_and_subtitles` only combines an existing narration file with an existing MP4 and optional selectable SRT subtitles; it does not generate narration or music.
- Automated scene assembly, narration, music, subtitles, and export.
- Automatic extraction and rendering of the two Shorts.
- Executable SEO and thumbnail generation.
- YouTube upload, scheduling, and analytics integration.
- End-to-end B2 upload test on the deployed service.

The production queue is currently a tracking/state layer. It does not itself render videos or imply that a job is being processed automatically.

## Environment

Existing:
- `DATABASE_URL`
- `MCP_API_KEY`
- `GEMINI_API_KEY` (only for explicitly approved script-generation requests)
- `GEMINI_MODEL`
- `TELEGRAM_BOT_TOKEN`

Required for durable media intake:
- `B2_ACCOUNT_ID`
- `B2_ACCESS_KEY_ID`
- `B2_SECRET_ACCESS_KEY`
- `B2_BUCKET_NAME`

See [B2_SETUP.md](B2_SETUP.md). Never commit credentials.

## Cost and safety

- No paid service is purchased or upgraded automatically.
- No paid fallback is used when a free quota is exhausted.
- Gemini requests are counted before sending; the daily cap is 25 outbound attempts.
- Telegram media intake and production queue tracking do not call Gemini.
- Render's local filesystem is ephemeral; durable media belongs in B2.
- The production branch must not be deployed or merged without explicit owner approval.


## Telegram script retrieval

- `/storyboard <id>` retrieves only the full storyboard.
- `/flow <id>` retrieves only the copy-ready Google Flow prompts.
- These retrieval commands do not call Gemini; `/create <topic>` does.

## Phone-first production guide

See [PRODUCTION_RUNBOOK.md](PRODUCTION_RUNBOOK.md) for the practical mobile workflow from script review and Google Flow scene generation through editing, Shorts creation, and Telegram delivery. It documents manual steps and current limitations; it does not claim those steps are automated.


### Music and copyright

All music must pass the documented rights-evidence gate in [MUSIC_LICENSE_POLICY.md](MUSIC_LICENSE_POLICY.md). If permission for monetized YouTube synchronization cannot be verified, the track is omitted and the export remains without background music. No zero-claim guarantee is made.


- Media assembly requests are persisted in `media_processing_tasks` and processed by a single in-process worker using PostgreSQL row locking (`SKIP LOCKED`). `/queue` lists recent task status. Failed tasks receive one retry; stale running tasks are recovered after 60 minutes. This is durable across process restarts but is not a separately scaled worker service.
- This is a single in-process worker on the Render web service, not an independent always-on worker. Render free-instance sleep pauses processing until the service wakes. Queue delivery is at-least-once: a restart after output creation but before task completion can cause a duplicate output on retry. Check `/queue` and `/media` before manually retrying.
