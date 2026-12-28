# Oveixshow Production Runbook (Phone-First MVP)

This runbook describes the real, currently supported production path. It does not imply that rendering, editing, or YouTube publishing is automated.

## Current implementation boundary

- The Persian Telegram inline menu is the preferred user interface. Topic text is requested only after the owner taps a topic-creation or search action; legacy slash commands remain available for maintenance and compatibility.
- Script/storyboard generation uses Gemini and consumes quota only when the owner explicitly starts a generation action. Reading saved output does not call Gemini.
- The branch adds official read-only YouTube discovery and creator-source saving; live requests require `YOUTUBE_API_KEY` on Render.
- The branch adds button-first clip collections, private B2 uploads, clip ordering/removal, and a guarded rough-cut action that submits one ordered FFmpeg assembly task to the existing worker queue.
- An optional Claude edit-planning module produces validated EDL JSON from owner-provided clip metadata/transcripts. It is not yet connected to Telegram, does not inspect raw video frames or transcribe audio, and requires `ANTHROPIC_API_KEY` plus `ANTHROPIC_MODEL`.
- Visual generation is still a manual step. A production video-generation API and fixed voice provider/voice ID are not yet configured inside the backend.
- Do not mark a video delivered until a playable MP4 has been checked.

## Mandatory Parisa opening and Oveix Show logo motion

Every long-form video uses Parisa's Persian introduction before the main content. The logo motion is conditional, never a universal opener:

- If Parisa is visible and delivers the introduction, mark that EDL segment `parisa_on_screen_intro`; immediately after it, insert the approved 8.04-second logo motion.
- If Parisa is not visible, her recorded Persian voice introduction must be present as a dedicated `parisa_voice_intro` segment; only then may the logo motion follow.
- If neither Parisa's on-screen introduction nor her voice introduction exists, omit the logo motion completely.
- The renderer rejects a logo segment unless it is in a 16:9 long-form edit and immediately follows one of those two Parisa-intro segment types. Shorts must omit the logo motion.

The logo segment uses EDL purpose `brand_intro` and the real approved asset only; never fabricate or approximate the logo. Its measured source duration is 8.042667 seconds and the EDL target is 8.04 seconds. The asset remains in the ChatGPT Library, not yet in private B2 storage, so automated insertion still depends on uploading it to B2 and configuring the object key.

For a final narrated long-form export, supply a full-timeline narration audio file and optionally an SRT file to `queue_edit_render`. The narration track must contain silence over the Parisa-intro/logo interval; the editor preserves the original Parisa-intro and logo audio and mixes them underneath the full narration track. This avoids playing Parisa's spoken introduction twice. Ordinary footage audio is intentionally discarded. Without a narration file, the EDL output retains only the Parisa-intro and logo audio; main-content narration remains to be added.

## Phone-first production sequence

### 1. Create and review the script
1. In the owner-only Oveixshow Telegram bot, tap the Persian topic/script creation button and send the topic when requested. This intentionally spends Gemini quota.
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
2. Arrange clips in storyboard order and trim them to the approved narration timing. Place Parisa's spoken intro first, then the approved Oveix Show logo-motion asset for exactly 8.040 seconds, then begin the main content immediately. If the logo asset is not available, stop and request the approved file rather than using a fake logo.
3. Add the approved Persian narration, subtitles, music, and sound effects. Keep speech clearly louder than music.
4. Use only licensed, original, or otherwise permitted music and footage.
5. Export MP4, 16:9, preferably 1080p at 30 FPS.
6. Watch the exported file from beginning to end. Check missing scenes, audio sync, subtitle readability, black frames, and playback.

### 4. Produce the two Shorts
1. Select two strongest self-contained moments from the approved long-form video(s) of the same production day; they may come from the same or different long videos.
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
- Daily target is 2–3 long videos and exactly 2 Shorts, with each Short sourced from a different long video. Treat this as a target, not a claim of current automated capacity.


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

## Telegram clip collections and rough-cut (development branch)

These controls are in PR #12 and are not live until the branch is approved for merge and deployment.

1. Tap **🎞 مجموعه کلیپ‌ها** in the Persian inline menu.
2. Upload user-owned video clips through the one-time private B2 upload link. Use **➕ افزودن کلیپ دیگر** for additional files.
3. Tap **📋 نمایش و مرتب‌سازی کلیپ‌ها** and use the up/down/delete controls to set the order.
4. Tap **🏁 پایان دریافت کلیپ‌ها**, then **🎬 ساخت مونتاژ اولیه**. The bot inserts one owner-scoped `assemble` task into PostgreSQL and stores its task ID on the collection to prevent duplicate submissions.
5. The existing worker normalizes and concatenates the clips into a silent MP4 and reports the output media ID and production job ID.
6. Review the file on a phone. This is only a rough cut: it does not add narration, subtitles, music, scene-level AI editing, Shorts, or YouTube publishing.

Legacy `/media`, `/assemble`, and `/mux` commands remain available for maintenance and compatibility.

Processing runs through the PostgreSQL-backed queue described below. If a worker stops mid-task, stale-task recovery can return eligible work to the queue. These commands do not generate narration or subtitle timing, add background music, or publish to YouTube.

## Persistent media processing queue (development branch)

`/assemble` and `/mux` now insert requests into the PostgreSQL table `media_processing_tasks`. The Render web process is configured with `DISABLE_MEDIA_WORKER=1`; the GitHub Actions one-task worker owns the queue. It claims at most one task per run with `FOR UPDATE SKIP LOCKED`, stores status/results/errors, and sends the owner a Telegram message when processing ends. The workflow is gated by `MEDIA_WORKER_ENABLED=true` and uses the repository Actions secrets described in `WORKER_DEPLOYMENT.md`. `/queue` shows the latest 20 requests. Each task gets at most two attempts. A task left in `running` after a process interruption is eligible for recovery after 60 minutes; recovery is checked periodically. This queue survives app restarts because the task record is in Postgres, but it is not an independent worker service and should be treated as a single-Render-instance MVP. Do not merge/deploy until CI passes and an end-to-end test with B2 media has been run.

Operational caveats: GitHub Actions is a scheduled, temporary worker, not an always-on service; scheduled starts may be delayed and at most one task is processed per run. The PostgreSQL queue preserves pending work between runs. Delivery is at-least-once: if a worker stops after uploading an output but before marking the task complete, a retry may create a duplicate output. A prior B2/FFmpeg smoke task verified download, normalization, concatenation, upload, and database registration; it did not validate AI editing or publish-ready quality. Check `/queue` and `/media` before retrying manually.
