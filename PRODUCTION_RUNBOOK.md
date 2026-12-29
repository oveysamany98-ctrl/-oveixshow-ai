# Oveixshow Production Runbook (Phone-First MVP)

This runbook describes the supported development-branch workflow. Deterministic FFmpeg analysis, EDL rendering, narration muxing, and reviewed-candidate Shorts rendering are implemented in the branch; they are not active on the live Render service until PR #13 is explicitly approved, merged, and deployed. YouTube publishing is not automated.

## Current implementation boundary

- The Persian Telegram inline menu is the preferred user interface. Use **📅 گزارش روزانه** for the current day's counts and **📊 وضعیت تولید** for job-status totals. In **📚 اسکریپت‌ها**, each saved script has one-tap actions for its full text, storyboard, scene-generation prompts, and SEO packages. Topic text is requested only after the owner taps a topic-creation or search action; legacy slash commands remain available for maintenance and compatibility.
- Script/storyboard generation uses Gemini and consumes quota only when the owner explicitly starts a generation action. Reading saved output does not call Gemini.
- The branch adds official read-only YouTube discovery and creator-source saving; live requests require `YOUTUBE_API_KEY` on Render.
- The branch adds button-first clip collections, private B2 uploads, clip ordering/removal, FFmpeg smart analysis, saved EDL drafts, and guarded render submission from Telegram.
- Smart analysis uses FFmpeg scene/silence signals, pacing profiles, optional SRT/WebVTT cue timing, and dialogue-safe protected intervals. It does not understand story meaning or transcribe audio.
- The optional Claude edit-planning module remains a separate paid opt-in; it is not required for deterministic smart analysis and requires `ANTHROPIC_API_KEY` plus `ANTHROPIC_MODEL`.
- Visual/video generation and source-clip selection still include manual steps. The Draft branch has a configured tiny-ava v2 CPU Parisa TTS adapter; this does not mean the owner's sample-3 voice candidate has final human approval or that production defaults are approved.
- Do not mark a video delivered until a playable MP4 has been checked.

## Mandatory Parisa opening and Oveix Show logo motion

Every long-form video uses Parisa's Persian introduction before the main content. The logo motion is conditional, never a universal opener:

- If Parisa is visible and delivers the introduction, mark that EDL segment `parisa_on_screen_intro`; immediately after it, insert the approved 8.04-second logo motion.
- If Parisa is not visible, her recorded Persian voice introduction must be present as a dedicated `parisa_voice_intro` segment; only then may the logo motion follow.
- If neither Parisa's on-screen introduction nor her voice introduction exists, omit the logo motion completely.
- The renderer rejects a logo segment unless it is in a 16:9 long-form edit and immediately follows one of those two Parisa-intro segment types. Shorts must omit the logo motion.

The logo segment uses EDL purpose `brand_intro` and the real approved asset only; never fabricate or approximate the logo. Its measured source duration is 8.042667 seconds and the EDL target is 8.04 seconds. The approved asset is currently saved in the ChatGPT Library, not yet in private B2 storage. To enable automatic insertion, upload that MP4 through Telegram, open **/media**, and tap **🎞️ ثبت لوگوموشن** beside the file. The bot verifies the 8.04-second duration and 16:9 aspect ratio and stores an owner-scoped reference in PostgreSQL; no Render secret or environment-variable change is needed.

For a final narrated long-form export, supply a full-timeline narration audio file and optionally an SRT or WebVTT file to `queue_edit_render`. The narration track must contain silence over the Parisa-intro/logo interval; the editor preserves the original Parisa-intro and logo audio and mixes them underneath the full narration track. This avoids playing Parisa's spoken introduction twice. Ordinary footage audio is intentionally discarded. Without a narration file, the EDL output retains only the Parisa-intro and logo audio; main-content narration remains to be added.

## Phone-first production sequence

### 1. Create and review the script
1. In the owner-only Oveixshow Telegram bot, tap the Persian topic/script creation button and send the topic when requested. This intentionally spends Gemini quota.
2. Save the returned script ID.
3. Retrieve `/script <id>` and review factual claims, Persian wording, story arc, and runtime.
4. Retrieve `/storyboard <id>`. Confirm scene durations add up to the target 10–15 minutes and that every scene has a clear visual purpose.
5. Tap **🎥 پرامپت‌های تصویری** beside the saved script, or use `/visuals <id>`, to receive each standalone scene-generation prompt as a separate copy-ready Telegram message. Review aspect ratio, clip duration, host continuity, and scene numbering before generating footage.

### 2. Generate footage with the selected visual-generation tool
1. Open the selected video-generation tool on the phone and use one scene brief at a time.
2. Generate landscape 16:9 footage for long-form scenes. Do not assume one generation creates a full scene or full 10–15 minute video.
3. For recurring host shots, use the approved host reference image whenever the selected tool supports reference input. Keep the host identity, room, blue chair, and that video's selected outfit consistent.
4. Generate each scene separately. Name exports with a stable sequence such as `L01_S001`, `L01_S002`, etc.
5. Record failed generations and retry only within available free credits. Never activate a paid plan or paid fallback automatically.

### 3. Assemble the long video
1. Import the scene clips into a phone editor such as CapCut, if available to the owner.
2. In the ready Telegram clip collection, designate one dedicated 1–30 second clip as **Parisa on-screen intro** or **Parisa voice intro**. Run **تحلیل هوشمند تدوین** to create a saved draft EDL. The plan places the selected Parisa intro first, then the approved OVEIX SHOW logo motion for 8.04 seconds, then main content. The render action remains blocked until the approved logo-motion file is uploaded to private B2 and registered from the **/media** list. Registration verifies its 8.04-second duration and 16:9 aspect ratio.
3. Add the full-timeline Persian narration and optional SRT/WebVTT subtitles through the narration finishing stage. The narration file must be silent during the Parisa/logo interval; the worker verifies the opening silence with FFmpeg before muxing and blocks the output if the speech would overlap the intro. Background music is optional and remains off by default. Draft supports owner-uploaded music only after the rights registry validates monetized-YouTube synchronization permission and supporting evidence; this is an owner attestation, not independent legal verification.
4. Use only licensed, original, or otherwise permitted music and footage.
5. Export MP4, 16:9, preferably 1080p at 30 FPS.
6. Watch the exported file from beginning to end. Check missing scenes, audio sync, subtitle readability, black frames, and playback.

### 4. Produce the two Shorts
1. Upload the approved same-day long-form MP4 file(s) to the private Telegram media library and note their media IDs from `/media`.
2. Select two self-contained moments from the final rendered video(s), using their actual final-render timecodes. They may come from the same or different same-day long videos. Each range must be 15–60 seconds, and two ranges from one source must not overlap.
3. In Telegram, tap **✂️ ساخت دو شورت** and send one of the exact commands shown:
   - Same source: `/shortsrender MEDIA_ID START1 END1 START2 END2`
   - Two sources: `/shortsrender MEDIA_ID1 MEDIA_ID2 START1 END1 START2 END2`
4. The bot validates owner scope, same-day source videos, range lengths, and overlap before queueing exactly two 9:16 renders. This step uses the supplied timecodes; it does not detect highlights, call Gemini, or invent scenes.
5. Wait for the worker to finish, then retrieve both files from `/queue` or `/media`. The original source audio is retained. Check the source moment, framing, audio, duration, and playback on a phone. This manual render does not generate captions or hook overlays; add/review captions separately before publication if required.

### 5. Deliver files through Telegram
1. Send each completed MP4 to the private bot when it is within Telegram's supported upload limit.
2. For larger files, request a one-time upload link with `/upload` and use the phone browser upload page.
3. Confirm the bot reports successful receipt. A received file is not the same as a rendered or approved video.
4. When a render job completes, use the inline **⬇️ دریافت فایل** button. It creates an owner-scoped private B2 download link that expires after 15 minutes. The **/media** library also provides download buttons for the 20 most recent files.
5. Keep the long videos and their corresponding Shorts clearly named so the manager can associate each Short with its source long video.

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
- Daily target is exactly 2 long videos and exactly 2 Shorts. Both Shorts must come from approved long-form video(s) produced that day; they may come from the same long video or from different long videos.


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
- mux_narration_and_subtitles(video_media_id, narration_media_id, subtitle_media_id, output_name) adds an existing narration audio file and, optionally, an existing .srt subtitle file to an assembled MP4. The narration must cover the video duration. Subtitle timestamps are validated against the video duration and stored as a selectable MP4 text track, not burned into the picture.
- All input media must belong to the same Telegram owner. The narration/subtitle files must first be uploaded to the media library.
- No background music is added by this tool. Music remains excluded unless its commercial YouTube licence has been checked and documented under MUSIC_LICENSE_POLICY.md.
- Review the resulting MP4 on a phone before moving its production job to ready_for_delivery. Check Persian subtitle rendering and audio synchronization in the target playback app.
- These tools do not generate narration, write subtitle timing, create Shorts, or publish to YouTube.

## Telegram clip collections and rough-cut (development branch)

These controls are in PR #13 Draft and are not live on the production service unless the PR is separately approved, merged, and deployed.

1. Tap **🎞 مجموعه کلیپ‌ها** in the Persian inline menu.
2. Upload user-owned video clips through the one-time private B2 upload link. Use **➕ افزودن کلیپ دیگر** for additional files.
3. Tap **📋 نمایش و مرتب‌سازی کلیپ‌ها** and use the up/down/delete controls to set the order.
4. Mark the dedicated Parisa intro clip as either **👩‍🎤 معرفی تصویری پریسا** or **🎧 صدای معرفی پریسا**. If no intro clip is selected, the smart EDL draft will not include the logo motion and cannot be queued as a long-form render.
5. Tap **🏁 پایان دریافت کلیپ‌ها**, then **🧠 تحلیل هوشمند تدوین**. The bot analyses up to 20 clips, stores a draft EDL, and reports the proposed cut count and duration. This is an advisory timing-based plan; review story continuity manually.
6. Open the saved plan. If the Parisa intro is selected, the EDL includes the 8.04-second brand intro immediately after it. The render action is available after the approved logo asset is uploaded and registered from **/media**; the bot checks its duration and aspect ratio before saving it.
7. **🎬 ساخت مونتاژ اولیه** remains available as a simple concatenation fallback. The worker reports the output media ID and production job ID.
8. Review every output on a phone. Narration, subtitles, licensed music, quality review, and YouTube publishing remain separate finishing stages.

Legacy `/media`, `/assemble`, and `/mux` commands remain available for maintenance and compatibility.

Processing runs through the PostgreSQL-backed queue described below. If a worker stops mid-task, stale-task recovery can return eligible work to the queue. These commands do not generate narration or subtitle timing, add background music, or publish to YouTube.

## Persistent media processing queue (development branch)

`/assemble` and `/mux` now insert requests into the PostgreSQL table `media_processing_tasks`. The Render web process is configured with `DISABLE_MEDIA_WORKER=1`; the GitHub Actions one-task worker owns the queue. It claims at most one task per run with `FOR UPDATE SKIP LOCKED`, stores status/results/errors, and sends the owner a Telegram message when processing ends. The workflow is gated by `MEDIA_WORKER_ENABLED=true` and uses the repository Actions secrets described in `WORKER_DEPLOYMENT.md`. `/queue` shows the latest 20 requests. Each task gets at most two attempts. A task left in `running` after a process interruption is eligible for recovery after 60 minutes; recovery is checked periodically. This queue survives app restarts because the task record is in Postgres, but it is not an independent worker service and should be treated as a single-Render-instance MVP. Do not merge/deploy until CI passes and an end-to-end test with B2 media has been run.

Operational caveats: GitHub Actions is a temporary one-task runner, not an always-on service; scheduled starts may be delayed and scheduled workflows run from the repository default branch. The Draft branch adds lease fencing and stage-indexed output checkpoints for assemble/mux, preventing duplicate committed database outputs after a checkpointed crash; a B2 object uploaded before its database checkpoint can still remain as an unreferenced attempt object. CI validates synthetic/isolated paths only. It does not prove a real branded video, live Telegram-to-B2 delivery, or daily production reliability. Check `/queue` and `/media` before retrying manually.


## Draft readiness snapshot — 2026-12-29

- PR #13 remains open and Draft. Validation baseline commit `1704363e9c66554d8d0f4b18278316d6dfe5cfce` completed all 13 GitHub Actions workflows successfully (13 success, 0 failure, 0 cancelled, 0 pending). This includes PostgreSQL worker recovery, system tests, PR checks, Telegram webhook sandbox, isolated B2 smoke, Parisa CPU TTS/video E2E, and thumbnail validation.
- The PostgreSQL integration exercised an isolated PostgreSQL 16 CI container, the one-shot worker, synthetic FFmpeg footage, and simulated B2/Telegram boundaries. It is not a live production or staging rehearsal.
- The Parisa delivery-preset workflow generated five initial audition presets and nine repeat WAVs across three warm presets. The repeatability audit found zero duration spread per preset and minimum pairwise waveform correlations of approximately 0.978–0.979. ASR WER/CER varied across repeats and remain diagnostic proxies only; they do not measure naturalness, prosody, MOS, or voice identity.
- The delivery-preset workflow uploaded two temporary GitHub Actions artifacts: `parisa-tiny-ava-v2-delivery-presets` and `parisa-tiny-ava-v2-repeatability-9samples`. They expire after 14 days; use them for controlled audition only, not as a production voice approval.
- Sample 3 (`brand_v_override`) remains the owner's current audition candidate only. No final Parisa voice profile is approved or locked; the neutral `baseline` remains the general worker default.
- Still not accepted as daily-use ready: isolated staging identities for Render, Neon, B2, and Telegram; owner-supervised real-media rehearsal; review of the actual long-form and two Shorts; and separate human approval of Parisa's voice.
- The approved logo-motion MP4 must be uploaded and registered in the intended private media environment before a branded render can be accepted. Keep its exact 8.04-second identity; do not substitute an approximation.
- The target remains two long-form videos and two Shorts per day, with both Shorts sourced from approved same-day long-form outputs. This is a product target, not a demonstrated daily throughput guarantee.
- No production worker activation, paid generation, YouTube publishing, merge, or deployment is authorized by this runbook.

## Draft readiness audit — 2026-12-29

This is a read-only evidence snapshot. It does not authorize resource creation, credential changes, a staging media task, merge, or deployment.

- Pull request #13 is open and Draft, not merged. Reviewed head: `f5b0e24aaca99ace0a097751683bd04bddf760ab`.
- GitHub Actions for that exact head returned 13 workflow runs; all 13 are completed successfully, with zero failed or in-progress runs. The set includes the full System Test, PR Checks, Persian Thumbnail Validation, Telegram Webhook Sandbox, PostgreSQL Worker Recovery, isolated B2 smoke, Parisa CPU/TTS/video checks, pronunciation/model comparison, and Delivery Presets. The Delivery Presets run is complete; do not describe it as still in progress. This is 13 observed runs, not 14.
- Render inventory currently exposes only one service: `-oveixshow-ai` (web service ID `srv-dco4d6uk1f9s73aiv1a0`). No separate staging service is present in the connected inventory.
- Neon inventory currently exposes one project, `my-neon-project` (project ID `frosty-mud-95537732`), with only the `production` branch (`br-billowing-sunset-blac1dfz`). No isolated staging project/branch is present in the connected inventory.
- A separate private B2 staging bucket and a separate staging Telegram bot/token have not been evidenced in this audit. Their existence must remain **unverified**, not assumed.
- The approved 8.04-second logo-motion MP4 is documented as a Library asset, but there is no evidence here that its exact bytes/checksum have been transferred to a private staging bucket or registered in staging Neon. Therefore branded staging render remains blocked. Do not register it against the production bot, production bucket, or production database.
- The safe logo path remains: after staging isolation is independently confirmed and separately authorized, upload the exact owner-approved MP4 through the staging bot; verify MP4, 640×360, measured duration near 8.04 seconds, and a recorded SHA-256; then use staging `/media` → `ثبت لوگوموشن` and verify the owner-scoped media reference. Never substitute a recreated logo.

**Current decision: NO-GO for real-media staging.** CI success proves only the checked synthetic/isolated paths. The next external prerequisites are a distinct staging Render service, Neon project, private B2 bucket, and Telegram bot. Creating or configuring those resources may incur cost or alter external settings, so it requires separate explicit owner authorization. Until then, continue only with Draft code/docs and synthetic CI; do not expose, rotate, or change any secret.


## Draft readiness audit — verified current head 2026-12-29 (supersedes earlier CI snapshots)

- PR #13 is still open, Draft, and not merged. Current head: `880e4941ffeec5a94d900e8d614d7fe4721a0278`.
- GitHub Actions for this exact head returned 13 workflow runs. All 13 runs are completed successfully, and each run's single job is completed successfully: Telegram Webhook Sandbox (52421845741), Parisa TTS Adapter Validation (52421845723), Oveixshow Persian Thumbnail Validation (52421845703), Isolated B2 Integration Smoke (52421845758), Parisa tiny-ava v2 Real CPU Smoke Test (52421845727), PostgreSQL Worker Recovery Integration (52421845738), Parisa TTS to Video End-to-End Smoke (52421845808), Oveixshow System Test (52421845714), Parisa Human Audition — Warm Baseline (52421845705), Parisa Persian TTS Model Comparison (52421845719), Parisa Persian Pronunciation Normalization Experiments (52421845742), Oveixshow Pull Request Checks (52421845779), and Parisa tiny-ava v2 Delivery Presets (52421845739). This supersedes older notes that said the latest thumbnail changes had no fresh Actions run or that Delivery Presets remained in progress.
- The current Render service inventory still contains only the existing `-oveixshow-ai` Web Service. It is configured to deploy `main`, with auto-deploy enabled, public URL `https://oveixshow-ai.onrender.com`, and Preview Environments disabled. Do not repoint this service to the Draft branch: that would change the code path serving the existing public Production URL.
- The existing Render service has these environment-variable names configured: `B2_APPLICATION_KEY`, `B2_BUCKET_NAME`, `B2_ENDPOINT_URL`, `B2_KEY_ID`, `DATABASE_URL`, `DISABLE_MEDIA_WORKER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `MCP_API_KEY`, and `TELEGRAM_BOT_TOKEN`. Values were not read or copied. These names establish that the current service has production integration settings, not that safe staging equivalents exist.
- A separate Render service, isolated Neon staging database, private B2 staging bucket, and separate Telegram staging bot have not been evidenced. Do not copy production credentials into a Draft service. In particular, startup runs database recovery/schema work and registers a Telegram webhook; a Draft instance using production credentials could mutate production state and redirect the production bot webhook.
- Therefore CI is green for the exact current Draft head, but live staging deployment remains blocked until isolated credentials and resource identities are supplied and verified. The correct deployment target is a separate staging service with its own Neon/B2/Telegram identities, not the current main-bound service. Do not merge, repoint the current service, enable the production worker, or create paid resources as a workaround.


## Draft update — Render liveness endpoint (2026-12-29)

- Added a minimal `GET /healthz` endpoint returning only `{"ok":true}`. It is a process liveness signal only; it does not claim that Neon, B2, Telegram, or Gemini are ready and exposes no credential or dependency details.
- Explicitly exempted only `/healthz` from MCP API-key middleware so Render's unauthenticated health probe can reach it. Existing MCP routes remain API-key protected; Telegram and media routes retain their existing behavior.
- Added unit tests for the response and middleware exemption. Updated PR Checks to run on Draft-branch pushes affecting server/tests/workflow and to curl `/healthz` during the server startup smoke test.
- Validation caveat: the 13/13 successful workflow set still applies to code head `880e4941ffeec5a94d900e8d614d7fe4721a0278`. Workflow run `52422826231` was observed in progress for an earlier intermediate commit and predates the final middleware exemption/test updates. The final Draft head must receive a fresh successful PR-check run before this liveness addition is considered CI-validated. Do not configure Render health checks or deploy based solely on the older 13/13 evidence.
- The existing Production Render service was not changed; no merge, deployment, secret change, resource creation, or worker activation occurred.


## Exact-head CI and staging status — 2026-12-29

- Rechecked PR #13 current head `2abba5f261a49943e9693e730369be203da67b9c`. It remains open, Draft, and unmerged.
- All 13 GitHub Actions pull_request runs for this exact head completed successfully; each of the 13 latest-attempt jobs was separately inspected and completed successfully. PR Checks job `162167268758` passed compile/import, FFmpeg narration/subtitle mux smoke, public `/healthz`, and MCP API-key protection.
- The commit after code head `8dbebe2c999c3f92f5d5b31981a722531eb6b28c` is documentation-only and changes only `STAGING_DEPLOYMENT_CHECKLIST.md`; no application code or workflow changed. Unlike older snapshots in this runbook, this exact-head run is current evidence for PR head `2abba5f261a49943e9693e730369be203da67b9c`.
- Infrastructure remains isolated from Draft: Render exposes only the existing Production web service on `main`; Neon exposes only the Production project and its `production` branch. A separate staging B2 bucket and Telegram bot/token have not been evidenced. Therefore no safe live staging deployment or real-media rehearsal can be completed yet.
- Keep `DISABLE_MEDIA_WORKER=1` for web service and do not enable `MEDIA_WORKER_ENABLED` against Production. Do not repoint the current Render service, copy Production credentials, or register a staging webhook until all separate staging identities are verified.
- No secrets were read/copied, no paid resources were created, and no Production configuration, webhook, worker, merge, or deployment was changed.


## Telegram owner bootstrap configuration (Draft security control)

For a fresh bot database with no `telegram_owner` row, first-owner claim is fail-closed. Before exposing a staging bot, configure both `TELEGRAM_OWNER_USER_ID` and `TELEGRAM_OWNER_CHAT_ID` through the staging service's protected environment/secret settings. Both must match the intended owner's numeric Telegram user ID and private chat ID; missing, malformed, or mismatched values cannot claim ownership. Do not place these identifiers in repository files, logs, screenshots, or public documentation. Existing installations with a populated owner row continue to authenticate against that stored row. This configuration requirement applies to fresh staging bootstrap and must not be used to alter Production owner state during Draft validation.
