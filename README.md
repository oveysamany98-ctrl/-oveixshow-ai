# Oveixshow AI Production System

Cloud-hosted production coordinator for the Oveixshow YouTube channel. The owner operates it from a phone; Telegram is the intake and status channel.

## Daily content policy

- 2–3 long-form videos per day, target duration 10–15 minutes.
- Exactly 2 Shorts per day.
- The two daily Shorts must be extracted from approved long-form video(s) produced that day; both may come from the same video or from different videos.
- Never publish without explicit owner approval.
- Never claim a video or output exists unless it has actually been generated and verified.

## Current architecture

- Python MCP server hosted on Render.
- PostgreSQL (Neon) stores usage accounting, scripts, Telegram ownership, upload tokens, media metadata, production jobs, and job history.
- Gemini-backed Persian script generation with daily request accounting; researcher instructions require a visual-continuity sheet and tool-neutral, scene-by-scene visual-generation briefs (English generation text, Persian guidance).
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
- Telegram commands: `/help`, `/upload`, `/status`, `/jobs`, `/report`, `/ideas`, `/auto`, `/create <topic>`, `/scripts`, `/script <id>`, `/media`, `/assemble <media_ids>`, and `/mux <video_id> <narration_id> [subtitle_id]` (phone-first media intake and rough-cut/narration assembly).

- The EDL long-form renderer preserves audio only from explicitly marked Parisa introduction and approved logo-motion segments; ordinary source footage is made silent before concatenation.
- `queue_edit_render` accepts optional owner-uploaded `narration_media_id` and `subtitle_media_id`. When narration is supplied, the worker automatically muxes it with the retained Parisa/logo audio and optional selectable SRT track. The full-timeline narration must be silent during the Parisa-intro/logo interval to prevent duplicate speech.
- Logo motion is allowed only immediately after `parisa_on_screen_intro` or `parisa_voice_intro` in a 16:9 long-form EDL. Shorts and videos without either Parisa introduction must omit it.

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
- `B2_ENDPOINT_URL`
- `B2_KEY_ID`
- `B2_APPLICATION_KEY`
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
- `/visuals <id>` is reserved for retrieving visual-generation briefs when the command is wired in.
- These retrieval commands do not call Gemini; `/create <topic>` does.

## Phone-first production guide

See [PRODUCTION_RUNBOOK.md](PRODUCTION_RUNBOOK.md) for the practical mobile workflow from script review and selected-tool scene generation through editing, Shorts creation, and Telegram delivery. It documents manual steps and current limitations; it does not claim those steps are automated.


### Music and copyright

All music must pass the documented rights-evidence gate in [MUSIC_LICENSE_POLICY.md](MUSIC_LICENSE_POLICY.md). If permission for monetized YouTube synchronization cannot be verified, the track is omitted and the export remains without background music. No zero-claim guarantee is made.


- Media assembly requests are persisted in `media_processing_tasks` and claimed using PostgreSQL row locking (`SKIP LOCKED`). `/queue` lists recent task status. Failed tasks receive one retry; a worker heartbeat refreshes the task lease.
- The default deployment still runs one in-process worker on Render. The feature branch adds `worker.py` for a separate Linux worker process and `DISABLE_MEDIA_WORKER=1` to disable the embedded Render worker after a separate worker has passed its test. See [WORKER_DEPLOYMENT.md](WORKER_DEPLOYMENT.md). Do not disable the Render worker until the external worker is running and verified.
- Queue delivery is at-least-once: a restart after output creation but before task completion can cause a duplicate output on retry. Check `/queue` and `/media` before manually retrying. The current assembly operations are still rough-cut/mux tools, not the complete AI editor or publish-ready pipeline.


## Topic selection modes

- Manual: send `/create <topic>` to start a script from a topic chosen by the owner.
- Assisted / hybrid: send `/ideas` to generate eight Persian topic proposals, then choose one and send it with `/create <topic>`.
- Automatic: send `/auto` to generate proposals, have AI choose one, and generate its script. This uses multiple Gemini requests.
- The current idea generator is deliberately honest: it creates trend-inspired proposals but does not claim live YouTube trend verification. Live trend-source integration remains future work; automatic AI selection among generated proposals is implemented.
- Topic suggestions consume Gemini request quota. They do not create scripts or start video production by themselves.


## Optional Claude edit planner\n\nThe optional `claude_editor.py` module produces validated, schema-constrained edit decision lists from owner-provided clip metadata and transcripts. It requires `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL`, is not called at startup, and does not yet render the EDL. See `CLAUDE_EDITOR.md`.\n\n## Clip collection rough-cut queue

Telegram clip collections can now be marked ready and submitted once to the existing ordered FFmpeg assembly queue. The resulting rough cut is a basic normalized concatenation only; it is not AI-directed editing, narration, subtitles, or a publish-ready reaction video. See `CLIP_COLLECTIONS.md`.

## YouTube discovery

The YouTube Data API v3 client and first Telegram discovery workflow are in youtube_discovery.py and server.py. Telegram supports regional popular-video browsing, keyword search, selecting a result as an inspiration source, saving selected video/channel references in PostgreSQL, and listing saved sources. Send `ویدیو: <link>` or `کانال: <link>` to save a direct reference. Configure YOUTUBE_API_KEY as a Render secret to enable live requests. User-uploaded clip grouping, detailed creator-style analysis, reaction scripting, and final AI editing remain follow-up work; see YOUTUBE_DISCOVERY.md. The client does not download or reuse other creators' footage.


The recurring virtual host's mandatory identity, voice, studio, natural-motion and visual quality rules are defined in `agents/virtual_host_continuity.md` and enforced by both the researcher and video producer agent instructions. The saved reference image is named «یوتیوبر مجازی». A concrete persistent voice provider/ID still needs configuration before voice identity can be technically guaranteed.
