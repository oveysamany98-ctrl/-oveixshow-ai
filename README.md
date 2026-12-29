# Oveixshow AI Production System

Cloud-hosted production coordinator for the Oveixshow YouTube channel. The owner operates it from a phone; Telegram is the intake and status channel.

## Daily content policy

- Exactly 2 long-form videos per day.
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
- Official read-only YouTube trend, video, and channel discovery; selected references guide original scripts without copying source content.
- Persian topic/storyboard workflow with independent, detailed English visual prompts delivered as separate Telegram messages.
- Button-first clip collections with ordering/removal and owner-scoped B2 upload intake.
- FFmpeg scene/silence analysis, pacing suggestions, dialogue-protected cut planning, and a reviewable EDL draft.
- Telegram smart-edit workflow: designate a dedicated Parisa on-screen or voice-intro clip, place the approved 8.04-second logo motion immediately after it, save the draft, and guard render submission until the owner uploads and registers the verified logo-motion MP4 from the private media library.
- Ordered FFmpeg EDL rendering for 16:9 and 9:16, with restrained camera-motion presets.
- Daily Shorts planning and sequential rendering from two already-reviewed, non-overlapping highlight candidates; the selected source audio is retained. The owner-only Telegram menu includes **✂️ ساخت دو شورت** and accepts `/shortsrender` with one or two same-day source media IDs plus exact time ranges. It makes no Gemini call and never invents highlight timestamps. Automatic semantic highlight detection, hook overlays, and Shorts subtitle generation are not claimed.
- Telegram output delivery includes owner-scoped, 15-minute private download links for completed render jobs and an inline download action for the recent media library.
- Telegram commands: `/help`, `/upload`, `/status`, `/jobs`, `/report`, `/ideas`, `/auto`, `/create <topic>`, `/scripts`, `/script <id>`, `/media`, `/assemble <media_ids>`, `/mux <video_id> <narration_id> [subtitle_id]`, and `/shortsrender` (two owner-reviewed same-day 15–60 second time ranges). The saved-script menu lets the owner reopen the latest persisted SEO package without another Gemini request, explicitly regenerate it (one accounted Gemini call), or start a Shorts SEO package flow. The owner supplies the exact approved excerpt and 15–60 second source timecodes with `/shortseo <script_id> <start_seconds> <end_seconds> | <exact_excerpt>`; the generated package is saved and includes a copy-ready 9:16 thumbnail prompt. Reopening a saved package displays its long-form and Shorts metadata without another Gemini request. After review, the owner may explicitly generate a 1K 16:9 or 9:16 PNG thumbnail through Telegram; each package/format is generated once and then reused; a durable lock prevents concurrent duplicate image requests and expires stale locks after 15 minutes. One accounted image-model request is charged against the daily Gemini request limit, B2 access is checked before generation, and the private object is size-verified and exposed through the owner-scoped 15-minute download action. Image generation may consume paid quota and never auto-publishes. Before spending an image request, the worker checks that a Persian-capable font and Pillow RAQM shaping are available; it then applies the package's recommended Persian title with right-to-left shaping, a fitted high-contrast text panel, and PNG output. `OVEIXSHOW_FONT_PATH` can point to a licensed Persian-capable TTF if the host's default DejaVu/Noto font is unavailable.

- The 16:9 long-form EDL renderer preserves audio only from explicitly marked Parisa introduction and approved logo-motion segments; ordinary source footage is made silent before narration is mixed. The 9:16 `short_highlight` renderer preserves the selected source video's original audio so Shorts are not rendered silently.
- `queue_edit_render` accepts optional owner-uploaded `narration_media_id` and `subtitle_media_id`. When narration is supplied, the worker automatically muxes it with the retained Parisa/logo audio. Persian SRT/WebVTT captions are styled with Noto Sans Arabic and burned into the video pixels only; no selectable or embedded MP4 subtitle track is retained. The full-timeline narration must be silent during the Parisa-intro/logo interval; the worker verifies that opening silence with FFmpeg before muxing to prevent duplicate speech.
- Logo motion is allowed only immediately after `parisa_on_screen_intro` or `parisa_voice_intro` in a 16:9 long-form EDL. Shorts and videos without either Parisa introduction must omit it.

- MCP tools: `list_incoming_media`, `list_production_jobs`, `update_production_job`, `analyze_edit_sources` (FFmpeg scene/silence analysis and EDL planning), `queue_edit_render` (owner-scoped EDL render), `queue_daily_shorts_render` (two reviewed Shorts), `assemble_video_from_media` (silent visual MP4 rough cut), and `mux_narration_and_subtitles` (adds an existing narration track and optional burned-in-only SRT/WebVTT captions; no background music). Telegram exposes the owner workflows through Persian inline buttons; tasks are persisted in the PostgreSQL-backed worker queue and can be inspected with `/queue`.
- Backblaze B2 setup guide: [B2_SETUP.md](B2_SETUP.md).

## Remaining work

The Draft branch has substantial automated and isolated CI coverage, but the daily-use MVP is **not yet accepted**. The remaining release gates are:

- Prove staging isolation with distinct Render service/environment, Neon project/database, private B2 bucket and Telegram bot; record resource identities only and keep secrets out of documentation.
- Complete one owner-supervised real-media staging rehearsal using authorized test assets and staging-only credentials. Do not use production services or production media.
- Upload and register the exact approved OVEIX SHOW logo-motion MP4 in the intended private media environment, then verify its identity and placement after a valid Parisa introduction.
- Have the owner inspect the actual downloaded long-form MP4 and both same-day Shorts for playback, narration sync, Persian caption readability, composition, framing and source-range correctness.
- Parisa voice-profile approval is complete: the owner listened to and approved sample 3 (`brand_v_override`) on 2026-12-29. Remaining voice acceptance is real-media review of pronunciation, synchronization, naturalness, pacing and fatigue in generated narration.
- Demonstrate the end-to-end daily operating procedure and realistic throughput before claiming the target of exactly two long-form videos and two Shorts per day is achievable.
- Keep production worker cutover, YouTube publishing, scheduling and analytics outside the MVP until separately authorized.

Already implemented in Draft: CPU Parisa TTS and Persian normalization, Persian subtitle generation with burned-in-only MP4 captions, final media QC, Persian thumbnail composition, owner-triggered SEO/thumbnail packaging, PostgreSQL task recovery/checkpoints, and rights-gated optional music (off by default). CI success validates the specific synthetic/isolated test paths only; it does not satisfy the real-media staging or owner-review gates.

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
- Queue processing uses bounded retries, lease fencing, and stage-specific output checkpoints. Assemble/mux outputs are registered atomically with their task checkpoints; after a crash following checkpoint commit, recovery reuses the saved output instead of rerendering it. A B2 upload that occurs before its Neon checkpoint can still leave an unreferenced attempt object, handled separately by the age-gated orphan inventory. This is not a distributed exactly-once transaction across B2 and Neon. Check `/queue` and `/media` before manually retrying. The current system is not yet the complete AI editor or an automated publishing pipeline.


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


The recurring virtual host's mandatory identity, voice, studio, natural-motion and visual quality rules are defined in `agents/virtual_host_continuity.md` and enforced by both the researcher and video producer agent instructions. The saved reference image is named «یوتیوبر مجازی». The Draft TTS adapter uses tiny-ava v2 Parisa speaker ID 0. Sample 3 (`brand_v_override`) is the owner's approved Parisa voice profile (2026-12-29); this does not itself authorize production activation, merge, or deployment. This does not guarantee visual identity outside the configured face-QC gate.


## Parisa identity quality control

The owner can register the canonical Parisa reference image from Telegram `/media` after uploading it via `/upload`. Image registration validates file signature, decode, size, and resolution. An optional local OpenCV YuNet + SFace provider is available for CPU inference. Visible Parisa intro/outro EDL clips are blocked unless the local provider passes; voice-only intro mode does not require face matching. Real-video validation still depends on provisioning model files and calibrating the threshold. See [PARISA_REFERENCE_SETUP.md](PARISA_REFERENCE_SETUP.md), [PARISA_LOCAL_FACE_QC.md](PARISA_LOCAL_FACE_QC.md), and [PARISA_IDENTITY_QC.md](PARISA_IDENTITY_QC.md).


## Rights-gated background music (Draft)

Background music is disabled by default. The optional long-form render path accepts an owner-uploaded audio asset only after `register_background_music_rights` records an explicit owner attestation, a traceable evidence reference, covered territory, monetized-YouTube synchronization permission, and (when applicable) an expiry date. CC BY assets also require the exact attribution text. Expired, unregistered, unsupported, non-monetized, or evidence-free tracks fail closed.

When approved music is selected in `queue_edit_render(background_music_media_id=...)`, the final FFmpeg mux loops it to the video duration, applies a conservative 10% bed level, and sidechain-ducks it under Parisa's narration while preserving the existing logo-motion audio mix. No music is selected automatically and no catalog is scraped. Rights metadata is an owner attestation, not independent legal verification; keep the original license/receipt/permission proof. See `background_music.py` and `tests/test_background_music.py`.


## Final media quality control (Draft)

The final narration mux is fail-closed: before upload, the worker uses ffprobe to validate a single H.264 video stream, yuv420p, preserved dimensions/orientation, supported frame rate, one AAC mono/stereo audio stream, duration synchronization, and the absence of any embedded subtitle stream (captions are burned into video frames only). It fully decodes video/audio, checks measured audio peak/mean levels, and rejects a mostly-black output. Audio is peak-limited before encoding. The same checks run against the real CPU TTS E2E MP4 in CI. A passing automated gate does not replace human review of visual composition, Persian pronunciation, caption readability, or creative pacing.


## Telegram-to-delivery integration (Stage 11, Draft)

A synthetic private Telegram `clip_rough_cut` update now exercises the real webhook handler and owner check, inserts the expected assemble task into an isolated in-memory queue, and hands that exact task to the real one-shot worker loop. The worker's synthetic completion is sent through the notification helper and includes the owner-facing media-download callback. CI forbids real Telegram API calls and uses no production database, B2 bucket, or live queue.

This is a cross-component contract test, not a live Telegram/B2 delivery. The separate Parisa video E2E job validates actual CPU TTS, Persian subtitles, FFmpeg MP4 mux, and final media QC; the isolated B2 and Neon staging smokes validate their respective storage/database paths. Human review of the downloaded final file remains required.


## Draft SEO package generation

The `generate_seo_package` MCP tool reads a saved script and generates a persisted, schema-validated Persian long-form SEO package (three title options, recommended title, description, hashtags, keywords, thumbnail concept, and an English 16:9 image prompt). It generates separate Shorts metadata only when an exact approved excerpt and valid 15–60 second source timecodes are supplied. Packages are stored in `seo_packages`, returned for human review, and can be retrieved later with `get_seo_package(package_id)`. This tool does not generate thumbnail image files, render, or publish. Telegram exposes owner-only buttons to reopen saved packages or explicitly regenerate them.
