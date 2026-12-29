# Oveixshow AI — Real-Media Staging Rehearsal & Asset Readiness Checklist

**Status:** Draft preparation only. This document is a plan and evidence sheet; it does not authorize a live run.

## 0. Non-negotiable safety boundary

- [ ] Use a dedicated staging deployment, staging database, private staging object-storage bucket (Neon or B2), and staging Telegram bot/token. Do not point this rehearsal at production services.
- [ ] Confirm staging credentials are distinct from production credentials. Never paste secrets into GitHub, this file, screenshots, or chat.
- [ ] Confirm no production worker is running or being enabled as part of this rehearsal. Do not change MEDIA_WORKER_ENABLED, DISABLE_MEDIA_WORKER, Render environment variables, schedules, or deployment settings.
- [ ] Do not invoke a paid model/API, purchase credits, enable a paid fallback, or generate paid media. Use already-authorized/local CPU assets only.
- [ ] Keep the staging object-storage bucket private. Use a clearly named, isolated test prefix/bucket; never delete or overwrite existing objects.
- [ ] Use only owner-provided, licensed, or otherwise authorized test footage/audio. No third-party footage without permission.
- [ ] Do not publish, schedule, or upload anything to YouTube.
- [ ] If isolation cannot be demonstrated, STOP. Do not substitute production resources.

**Required staging identifiers (record names/IDs only; never secrets):**

| Item | Staging value / evidence |
|---|---|
| Staging app/deployment | Render `oveixshow-ai-staging` (deployment remains separately gated) |
| Staging database identifier | Neon `oveixshow_staging` on branch `staging` |
| Private staging object-storage bucket | Neon `oveixshow-staging-media` (private; live transfer not yet proven) |
| Staging Telegram bot identity | Pending owner creation via BotFather; Production bot must not be reused |
| Test owner/chat identity | Pending; verify owner-only access |
| Rehearsal operator and date | Pending |

## 1. Asset inventory and admission checks

Record each asset's filename, type, duration/dimensions, source/rights, checksum, and staging media ID after upload. Do not store the asset bytes or credentials in this repository.

### Required branding and host assets

- [ ] **Approved OVEIX SHOW logo motion** — use the exact owner-approved MP4, not a recreated substitute. Expected characteristics: MP4, 640×360 (16:9), approximately 8.04 seconds (source measured duration previously recorded as 8.042667 s; EDL target 8.04 s). Verify playback, dimensions, duration, and checksum before registration.
- [ ] Upload the logo motion only to the private staging bucket using the staging bot's authorized upload flow.
- [ ] In staging /media, register the uploaded logo using the button labelled «ثبت لوگوموشن». Confirm the bot accepts the measured duration/aspect ratio and returns the expected owner-scoped registration. Do not register a production asset or alter a production pointer.
- [ ] **Parisa intro choice:** record one of (a) approved visible/on-screen intro, or (b) approved voice-only intro. A logo may follow only a valid dedicated Parisa intro in a 16:9 long-form EDL; it must never appear in Shorts.
- [ ] If using a visible Parisa intro/body shot: confirm the approved face reference and the required YuNet/SFace model files are available in staging, their checksums are verified, and the face-QC threshold has been calibrated against approved samples. If these prerequisites are missing, use a voice-only intro for this rehearsal or mark the visible-host path BLOCKED; do not bypass the gate.
- [ ] If using a voice-only intro: confirm the dedicated voice-intro clip is approved and correctly tagged; visible-face QC is not required for that clip.
- [x] **Parisa voice profile:** sample 3 / `brand_v_override` was listened to and explicitly approved by the owner on 2026-12-29. The gated worker profile is speed 0.96, pitch shift 0.02, pitch range 1.12. Real-media narration synchronization, pronunciation and output quality still require review; approval does not authorize production activation.

### Required content and media inputs

- [ ] Owner-approved Persian script with spoken text clearly separated from storyboard/visual prompts.
- [ ] Owner-authorized source clips for a long-form 16:9 test, with a recorded order and rights/source note for each clip.
- [ ] Dedicated Parisa intro clip and the exact approved logo motion, if testing the branded opening.
- [ ] Full-timeline narration WAV generated using already-authorized CPU/local assets; verify the narration is silent over the Parisa-intro/logo interval to prevent duplicate speech.
- [ ] Persian SRT or WebVTT with timestamps inside the final video duration; review RTL shaping and punctuation.
- [ ] Two owner-reviewed, non-overlapping Shorts excerpts from the same approved test-day long-form source(s), each 15–60 seconds, with exact source timecodes and selected audio. Do not invent excerpts/timecodes.
- [ ] Background music remains OFF. Only consider it in a separate rehearsal if the owner has already registered and retained evidence for monetized-YouTube synchronization rights; no rights evidence means no music.

### Technical prerequisites

- [ ] FFmpeg and ffprobe available in the staging worker image; the FFmpeg build exposes the subtitles/libass filter.
- [ ] Noto Sans Arabic (or the project's approved Persian-capable font) is installed and verified.
- [ ] CPU TTS model/G2P assets match pinned checksums and are already cached/provisioned; no paid download or fallback.
- [ ] Sufficient temporary disk space exists for source files, intermediates, and outputs. Record free space before and after the run.
- [ ] Staging DB schema is at the expected revision; all test rows are owner-scoped and use a unique rehearsal identifier.
- [ ] Staging object-storage access is limited to the test bucket and staging credentials; confirm no production bucket is configured.

## 2. Preflight — evidence required before starting

- [ ] Reconfirm PR #17 is open and Draft; record current branch head SHA.
- [ ] Reconfirm latest checks correspond to that exact head SHA. Do not treat checks on an older commit as validation of later changes.
- [ ] Verify the staging bot rejects a non-owner identity without exposing media or task details.
- [ ] Verify staging database and object-storage bucket identifiers are not production identifiers.
- [ ] Verify all required asset files can be opened locally and their metadata/checksums recorded.
- [ ] Verify there is no existing task with the rehearsal ID; use a new unique ID.
- [ ] Verify no automatic schedule or worker gate is enabled. For this plan, use only a separately authorized, manually controlled staging process; do not start a production worker.
- [ ] Capture a baseline list of staging media/task records and staging bucket object keys under the test prefix. Never run broad cleanup.

**Preflight decision:** ☐ GO — all checks evidenced  ☐ NO-GO — one or more checks missing  
Operator: __________  Date/time: __________  Rehearsal ID: __________

## 3. Controlled rehearsal sequence

Only proceed after the owner/operator explicitly confirms the staging isolation and authorizes this staging test.

1. **Intake:** upload one small authorized source clip and required test assets through the staging Telegram bot. Confirm upload completion, declared/downloaded byte count, private staging object, and owner-scoped Neon media record.
2. **Registration:** register the approved logo motion in staging and verify the saved media reference points to the exact uploaded object. Confirm no production pointer changed.
3. **Queue:** create one uniquely identified staging task from approved test inputs. Confirm /queue shows the expected owner, task type, and status; confirm a second user cannot inspect it.
4. **Long-form assembly:** produce one short 16:9 staging MP4. Verify Parisa intro → exact 8.04-second logo motion → main content ordering. If there is no valid intro, the logo must be absent and the branded test must be marked blocked rather than forced through.
5. **Narration and captions:** mux the authorized full-timeline narration and Persian captions. Verify opening silence, speech synchronization, burned-in caption pixels, selectable mov_text subtitle stream, RTL readability, and no caption overflow.
6. **Final QC:** run ffprobe inventory, full decode, duration/sync checks, audio peak/mean checks, frame/black-screen checks, and playback verification. A green automated QC result does not replace human review.
7. **Shorts:** render exactly two owner-reviewed, non-overlapping 9:16 excerpts of 15–60 seconds from the approved same-day long-form source. Verify selected source audio, portrait dimensions/orientation, captions if supplied, duration, full decode, and playback.
8. **Delivery:** deliver only through the staging bot's private owner-scoped download action. Download each output and open it on a phone. Do not call an output delivered until it is playable and inspected.
9. **Recovery/idempotency:** only if separately approved, use a disposable staging task to test one controlled interruption/recovery. Verify one committed output per task/stage/index and no duplicate media/job rows. Do not simulate failure against a production task.
10. **Cleanup:** remove only the exact rehearsal objects/rows created for this rehearsal, after confirming IDs and ownership. Preserve logs/evidence with secrets redacted. Do not run orphan cleanup or broad bucket deletion.

## 4. Human review and acceptance record

For each downloaded file, record the filename, media ID, checksum, duration, dimensions, playback app/device, reviewer, and result.

| Review item | Pass / Fail / Blocked | Notes |
|---|---|---|
| Long-form MP4 opens and fully plays | Pending | |
| Parisa intro is present and correctly placed | Pending | |
| Logo is exact, 8.04 s target, after valid intro only | Pending | |
| Narration timing and opening silence are correct | Pending | |
| Persian captions are readable, correctly shaped RTL, and synchronized | Pending | |
| No embedded subtitle track; Persian captions are visibly burned into video frames | Pending | |
| No black/frozen frames, corrupt audio, or unintended silence | Pending | |
| Short 1: 9:16, 15–60 s, approved excerpt/audio | Pending | |
| Short 2: 9:16, 15–60 s, non-overlapping approved excerpt/audio | Pending | |
| All files are downloadable privately by owner | Pending | |
| No duplicate output/media/job rows after approved recovery test | Pending / N/A | |
| No production resource, paid API, or publishing action was used | Pending | |

**Parisa voice approval is a separate decision:** ☐ Not evaluated ☐ Evaluation only ☐ Approved by owner  
Do not infer approval from CI, automated ASR, or a successful render.

## 5. Stop conditions

Stop immediately and mark the run BLOCKED if:
- any production endpoint, production database, production B2 bucket, live bot, or production worker is detected;
- owner authorization, asset rights, or staging isolation is unclear;
- an asset checksum/format/duration does not match the approved record;
- owner-only access fails or secrets appear in logs;
- the logo is inserted without a valid Parisa intro, appears in a Short, or is not the exact approved file;
- narration overlaps the intro/logo interval, subtitles fail to render, or output QC fails;
- a task creates duplicate committed outputs or recovery behavior is unclear;
- any step would require paid usage, a deployment, a merge, production worker activation, or YouTube publishing.

Do not retry blindly. Preserve the task ID and redacted diagnostic evidence, then investigate in Draft/staging only.

## 6. Rehearsal closeout

- [ ] All test outputs opened and reviewed by the owner.
- [ ] All staging-only test rows and exact test objects reconciled.
- [ ] No unrelated media/object was changed or deleted.
- [ ] Logs/screenshots contain no secrets or private access tokens.
- [ ] Failures and blockers recorded with task IDs and reproducible steps.
- [ ] Owner has separately accepted or rejected the actual long-form and both Shorts.
- [ ] Owner has separately accepted or rejected Parisa voice.
- [ ] PR #17 remains open and Draft.

**Outcome:** ☐ PASS (staging rehearsal only) ☐ FAIL ☐ BLOCKED ☐ NOT RUN  
Owner reviewer: __________  Date: __________  Evidence location: __________

Passing this rehearsal does not authorize merge, production deployment, production worker activation, paid API usage, or YouTube publishing. Those require separate explicit owner authorization.


## Provisioned isolated staging resources (2026-12-29)

Resource identities only; never store connection strings, tokens, or secret values here.

- Neon project: `oveixshow-ai-staging` (`misty-shape-29586704`).
- Neon default branch/database: `staging` / `oveixshow_staging` (`br-misty-band-bl5jpva2`).
- Neon database verified: public schema currently has 0 tables; staging is not a clone of production data.
- Render web service: `oveixshow-ai-staging` (`srv-dcpi21avcj2c73bm4oqg`), Virginia, Free plan, URL `https://oveixshow-ai-staging.onrender.com`.
- Historical initial-provisioning snapshot: Render auto-deploy was disabled and the service was suspended; no successful deploy had been performed at that snapshot. See the later Neon Object Storage staging preflight section for the more recent observed service state.
- Staging Render environment was reset to a staging-only database connection, a unique staging MCP key, and `DISABLE_MEDIA_WORKER=1`. Previous S3 credential variables were removed. Values are intentionally not recorded.
- GitHub infrastructure branch: `infra/isolated-staging-foundation`.
- PR #17 current head has 9/9 CI checks passing, remains Draft and unmerged.

### Remaining manual provisioning gates

- [ ] Create a separate private B2 staging bucket and restricted staging application key in Backblaze. No Backblaze connector is available here; never reuse production bucket credentials.
- [ ] Create or authorize a separate Telegram staging bot and store its token only in the staging secret manager. The existing production bot must not be redirected.
- [ ] Confirm staging Render variables contain only staging credentials before the first staging deploy.
- [ ] Keep media worker disabled until a staging-only worker path is validated.
- [ ] First deploy is a staging-only deploy and requires separate explicit authorization; production merge/deploy remains prohibited.


## Storage and Telegram staging handoff (2026-12-29)

### Neon Object Storage — PR #18 Draft implementation

- Neon Object Storage is enabled on the dedicated staging branch in `aws-us-east-1`, an eligible region.
- Private bucket `oveixshow-staging-media` exists and is currently empty.
- Branch-scoped credential `oveixshow-staging-render-media` exists with only `storage:read` and `storage:write` scopes; its secret is stored only in Render Staging and is never recorded here.
- PR #18 adds an explicit `STORAGE_BACKEND=neon` path to `b2_storage_client()`. It uses only the dedicated `AWS_*` variables and `STAGING_MEDIA_BUCKET`, enforces HTTPS Neon branch endpoints and path-style S3 addressing, and does not fall back to B2 credentials. B2 remains the default when `STORAGE_BACKEND` is unset.
- Unit tests cover the Neon client configuration, missing-bucket fail-closed behavior, rejection of non-Neon endpoints, and unknown backend values. CI passed 9/9 workflows for PR #18 head `bf215f94df6973319b72b444e1f6cf85fc88bd6b`.
- This is S3-compatible Neon storage, not Backblaze B2. Never copy Neon values into `B2_*` variables.

### Backblaze B2 — optional alternative, not the selected Neon path

Create a new private bucket with a distinct staging-only name (suggested: `oveixshow-staging-media`) in the chosen B2 region. Create an application key restricted to that bucket, with only the object read/write/list capabilities required by the app. Do not grant account-wide access and do not reuse the production key.

If the owner later chooses B2 instead of the selected Neon backend, the staging Render service would need these variables set from the B2 console values:

- `B2_ENDPOINT_URL`: `https://s3.<region>.backblazeb2.com` (exact region endpoint shown by B2).
- `B2_KEY_ID`: staging application key ID.
- `B2_APPLICATION_KEY`: staging application key secret.
- `B2_BUCKET_NAME`: exact staging bucket name.
- `DATABASE_URL`, `MCP_API_KEY`, and `DISABLE_MEDIA_WORKER=1` remain staging-only.

Do not deploy or start the staging service until all five B2 settings are present and verified. Never paste key values into GitHub files, issues, chat, or logs.

### Telegram staging bot — exact handoff

- Create a completely separate bot using Telegram's verified `@BotFather` account and `/newbot`.
- Suggested display name: `Oveixshow Staging`; choose a unique username ending in `bot`.
- Store the returned token directly in the staging Render secret/environment settings as `TELEGRAM_BOT_TOKEN`; never put it in GitHub or this checklist.
- The application calls `register_telegram_webhook()` at startup and registers `/telegram/webhook` using the staging service URL. Therefore, do not set a webhook manually and do not add the production bot token to staging.
- Do not start the service until the staging bot token is saved. Verify the webhook points only to `https://oveixshow-ai-staging.onrender.com/telegram/webhook` after a separately authorized staging-only deploy.

### Why two owner-only steps remain

The connected tools can manage Neon, Render and GitHub, but there is no Backblaze account/bucket management action and no Telegram BotFather action available in this session. These two external resources cannot be created or their secrets retrieved safely from here. No production bot, bucket, or credentials were touched.


## Neon Object Storage staging preflight — 2026-12-29

**Current status: PREPARED / LIVE S3 TRANSFER NOT RUN / DEPLOY NOT AUTHORIZED.**

- Dedicated Neon staging project: `oveixshow-ai-staging`; branch `staging` (`br-misty-band-bl5jpva2`); database `oveixshow_staging`.
- Neon storage endpoint is enabled in `us-east-1`; path-style addressing is required.
- Private staging bucket `oveixshow-staging-media` exists. Latest listing showed zero objects.
- Branch-scoped credential `oveixshow-staging-render-media` has only `storage:read` and `storage:write` scopes. Expiry: 2027-01-28. Never record its secret.
- Render Staging contains these key names: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`, `AWS_REGION`, `AWS_S3_FORCE_PATH_STYLE`, `STAGING_MEDIA_BUCKET`, plus the staging-only database/API/worker settings. Secret values are intentionally omitted.
- Render's variable-name inventory includes `STORAGE_BACKEND`, but the connector deliberately does not reveal its value. Its effective value (empty, `b2`, or `neon`) is therefore **unverified**; do not infer it from the key's presence. The service tracks `infra/isolated-staging-foundation`, but the latest live deploy is still the cleanup commit `4827bfc2`; auto-deploy is off. The new region-preflight code is in GitHub Draft only and has not been deployed. Do not change this switch or deploy without separate approval.
- Render service `oveixshow-ai-staging` is currently not suspended; it tracks branch `infra/isolated-staging-foundation`. Auto-deploy is off and its trigger is disabled. `DISABLE_MEDIA_WORKER=1` remains a staging-only safeguard. This status was read from Render; no resume, environment update, or deploy was performed in this audit.
- Current Neon bucket listing is empty. The available Neon management connector can inspect buckets/objects and mint presigned URLs, but it does not provide a raw S3 PUT/GET transfer action. Therefore, a real byte-for-byte upload/download test still needs the PR #18 application code running in an explicitly authorized Staging deployment, or a separately authorized S3 client execution path.
- Do not add Neon values under `B2_*` names. Do not set `STORAGE_BACKEND=neon` on the current Render branch.

### Exact live-test sequence after a separate Staging deploy approval

1. Confirm PR #18 head SHA is the deployed Staging code and Production remains untouched.
2. Confirm the service still uses only the Neon staging variables; then set `STORAGE_BACKEND=neon` on Staging only.
3. Keep the service's embedded media worker disabled; do not enable production or shared workers.
4. Generate a unique key under `staging-smoke/<run-id>/` and upload a small synthetic non-sensitive payload (for example a generated text file) to the private staging bucket.
5. Verify `head_object` content length and metadata, download with `get_object`, and compare the downloaded bytes' SHA-256 with the original.
6. Verify a presigned GET URL is private/authenticated as expected; do not publish it or store it in logs.
7. Delete only that exact unique test object and confirm its absence; leave the bucket and all unrelated objects untouched.
8. Record redacted evidence (run ID, object key, byte count, hashes, outcomes) and stop. No real user media, Telegram bot, Production worker, or YouTube publishing is involved.

- Telegram staging bot remains blocked on owner creation via BotFather; Production bot is untouched. This does not block a narrowly scoped S3 storage smoke test.
