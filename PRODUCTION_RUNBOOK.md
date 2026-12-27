# Oveixshow Production Runbook (Phone-First MVP)

This runbook describes the real, currently supported production path. It does not imply that rendering, editing, or YouTube publishing is automated.

## Current implementation boundary

- `/create <topic>` asks the Researcher to create and store a script package. It consumes Gemini quota.
- `/scripts`, `/script <id>`, `/storyboard <id>`, and `/visuals <id>` (retrieval command not yet wired) retrieve saved text. They do not call Gemini.
- Visual generation is currently a manual step using a tool selected by the owner. No provider-specific video-generation API is integrated.
- Telegram/B2 intake stores uploaded media and creates a tracking job. It does not render or edit video.
- Do not mark a video delivered until a playable MP4 has been checked.

## Phone-first production sequence

### 1. Create and review the script
1. In the private Oveixshow Telegram bot, send `/create <موضوع>` only when you intentionally want to spend Gemini quota.
2. Save the returned script ID.
3. Retrieve `/script <id>` and review factual claims, Persian wording, story arc, and runtime.
4. Retrieve `/storyboard <id>`. Confirm scene durations add up to the target 10–15 minutes and that every scene has a clear visual purpose.
5. Retrieve `/visuals <id>` (retrieval command not yet wired). Each generation prompt must be standalone and specify the correct aspect ratio and clip duration.

### 2. Generate footage with the selected visual-generation tool
1. Open the selected video-generation tool on the phone and use one scene brief at a time.
2. Generate landscape 16:9 footage for long-form scenes. Do not assume one generation creates a full scene or full 10–15 minute video.
3. For recurring host shots, use the approved host reference image whenever the selected tool supports reference input. Keep the host identity, room, blue chair, and that video's selected outfit consistent.
4. Generate each scene separately. Name exports with a stable sequence such as `L01_S001`, `L01_S002`, etc.
5. Record failed generations and retry only within available free credits. Never activate a paid plan or paid fallback automatically.

### 3. Assemble the long video
1. Import the scene clips into a phone editor such as CapCut, if available to the owner.
2. Arrange clips in storyboard order and trim them to the approved narration timing.
3. Add the approved Persian narration, subtitles, music, and sound effects. Keep speech clearly louder than music.
4. Use only licensed, original, or otherwise permitted music and footage.
5. Export MP4, 16:9, preferably 1080p at 30 FPS.
6. Watch the exported file from beginning to end. Check missing scenes, audio sync, subtitle readability, black frames, and playback.

### 4. Produce the two Shorts
1. Select two strong, self-contained moments from the day's approved long-form video content. They may come from the same long video or from different long videos.
2. Use the storyboard timecodes to locate the moments. Do not invent a source segment.
3. Reframe or regenerate footage vertically at 9:16 when a landscape crop would cut off important action or the host.
4. Add a strong opening hook and readable Persian subtitles.
5. Export each as MP4, preferably 1080x1920. Verify both files play correctly.

### 5. Deliver files through Telegram
1. Send each completed MP4 to the private bot when it is within Telegram's supported upload limit.
2. For larger files, request a one-time upload link with `/upload` and use the phone browser upload page.
3. Confirm the bot reports successful receipt. A received file is not the same as a rendered or approved video.
4. Keep the long videos and their corresponding Shorts clearly named so the manager can associate each Short with its source long video.

## Production naming convention

- Long video: `YYYYMMDD_L01_topic.mp4`, `YYYYMMDD_L02_topic.mp4`
- Scene clip: `L01_S001.mp4`, `L01_S002.mp4`
- Short: `YYYYMMDD_SH01_from_L01.mp4`, `YYYYMMDD_SH02_from_L02.mp4`

## Status meanings

- `received`: a file reached the intake storage.
- `reviewed`: the file was checked by a human.
- `ready_for_production`: approved inputs are available.
- `in_production`: editing or assembly is actively underway.
- `quality_check`: exported file is being checked.
- `ready_for_delivery`: playable export passed checks.
- `delivered`: owner received and accepted the output.
- `failed`: blocked; add a clear reason before retrying.

## Hard constraints

- No Gemini request unless the owner explicitly initiates `/create` or otherwise authorizes it.
- No paid service, subscription, credit purchase, or automatic paid fallback.
- No public YouTube upload or scheduling without explicit owner approval.
- Never claim that a script, storyboard, prompt package, or uploaded source file is a finished video.
- Daily target is 2 long videos maximum and exactly 2 Shorts, extracted from same-day approved long-form content. Treat this as a target, not a claim of current automated capacity.


## سیاست اجباری موسیقی و کپی‌رایت

- فقط موسیقی با مجوز روشن برای همگام‌سازی با ویدیو و انتشار/درآمدزایی در YouTube مجاز است.
- منبع اول، کتابخانه رسمی YouTube Audio Library است؛ شرایط انتساب هر قطعه جداگانه رعایت و مدرک آن نگهداری شود.
- «رایگان» یا «No Copyright» بودن عنوان ویدیو یا سایت، مدرک مجوز نیست.
- موسیقی معروف، ریمیکس، کاور و صدای ترند شبکه‌های اجتماعی بدون اجازه کتبی مناسب ممنوع است.
- مجوزهای Creative Commons باید موردبه‌مورد بررسی شوند؛ مجوزهای دارای محدودیت NonCommercial برای ویدیوهای درآمدزا قابل قبول نیستند.
- عنوان، سازنده، منبع دقیق، نسخه مجوز، تاریخ دریافت، متن انتساب و اجازه استفاده تجاری باید ثبت و مدرک ذخیره شود.
- اگر مجوز روشن نیست، موسیقی حذف می‌شود؛ خروجی بی‌موسیقی بهتر از ریسک بی‌دلیل است.
- هیچ قطعه‌ای تضمین صددرصدی در برابر Content ID ندارد؛ حتی مجوزدارها ممکن است اشتباهاً Claim شوند، پس مدرک نگهداری شود.
جزئیات کامل: `MUSIC_LICENSE_POLICY.md`.

## Automated assembly tools (MVP, not yet deployed)

The branch contains two server-side assembly tools. They are not available on the live Render service until the owner explicitly approves merging and deployment.

- assemble_video_from_media(media_ids, output_name, width, height) downloads selected video IDs from private B2 in the supplied order and creates a silent MP4 rough cut.
- mux_narration_and_subtitles(video_media_id, narration_media_id, subtitle_media_id, output_name) adds an existing narration audio file and, optionally, an existing .srt subtitle file to an assembled MP4. The narration must cover the video duration. Subtitles are stored as a selectable MP4 text track, not burned into the picture.
- All input media must belong to the same Telegram owner. The narration/subtitle files must first be uploaded to the media library.
- No background music is added by this tool. Music remains excluded unless its commercial YouTube licence has been checked and documented under MUSIC_LICENSE_POLICY.md.
- Review the resulting MP4 on a phone before moving its production job to ready_for_delivery. Check Persian subtitle rendering and audio synchronization in the target playback app.
- These tools do not generate narration, write subtitle timing, create Shorts, or publish to YouTube.

## Phone commands for automated rough-cut assembly (branch only)

These commands are included in the development branch but are not live until the owner explicitly approves deployment.

1. Upload video clips, narration audio, and optional UTF-8 SRT files to the private bot (or use `/upload` for large files).
2. Send `/media` to list the latest stored files and their numeric IDs.
3. Send `/assemble 12,13,14` with video IDs in the intended order. The bot stores the request in the PostgreSQL queue and replies with its task ID. The worker later sends the output media ID and job ID. The output is silent.
4. Send `/media` again to find the assembled MP4 and narration/SRT IDs.
5. Send `/mux 20 21 22` to add narration ID 21 and optional SRT ID 22 to video ID 20. Omit the third ID if no subtitle file is used.
6. Open and review the output on a phone. Subtitle track appearance depends on the playback app; it is not burned into the image.

Processing runs through the PostgreSQL-backed queue described below. If the process stops mid-task, a stale running task is eligible for retry after 60 minutes. These commands do not generate narration or subtitle timing, add background music, or publish to YouTube.

## Persistent media processing queue (development branch)

`/assemble` and `/mux` now insert requests into the PostgreSQL table `media_processing_tasks`. The Render process starts one queue worker on application startup. The worker claims one task at a time with `FOR UPDATE SKIP LOCKED`, stores status/results/errors, and sends the owner a Telegram message when processing ends. `/queue` shows the latest 20 requests. Each task gets at most two attempts. A task left in `running` after a process interruption is eligible for recovery after 60 minutes; recovery is checked periodically. This queue survives app restarts because the task record is in Postgres, but it is not an independent worker service and should be treated as a single-Render-instance MVP. Do not merge/deploy until CI passes and an end-to-end test with B2 media has been run.

Operational caveats: this is a single-process worker, not an always-on independent service. On Render's free instance, sleeping pauses processing until a request wakes the service. The database preserves queued requests, but delivery is at-least-once: if the process stops after an output is created but before the task is marked completed, a retry may create a duplicate output. Check `/queue` and `/media` before retrying manually. No real B2-backed end-to-end test has been completed yet.
