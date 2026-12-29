# Oveixshow AI — isolated Staging deployment checklist

**Status: BLOCKED — do not deploy until every isolation gate below is evidenced.**

This checklist is for deploying the current Draft branch to a new Render Web Service. It is not permission to repoint the existing Production service, reuse Production credentials, create paid resources, or activate the real media worker.

## 1. Non-negotiable isolation

The Draft app performs database work during startup and registers a Telegram webhook. A staging instance must never receive Production credentials.

| Component | Required staging identity | Gate |
|---|---|---|
| Render | New Web Service, separate from -oveixshow-ai, tracking feature/parisa-persian-tts | Not evidenced yet |
| Neon | Separate staging project/database with its own DATABASE_URL | Not evidenced yet |
| Backblaze B2 | Separate private staging bucket, application key restricted to that bucket | Not evidenced yet |
| Telegram | Separate staging bot and token; webhook must point only to staging | Not evidenced yet |
| Gemini | Separate/limited staging key or explicitly approved test quota; no automatic paid image requests | Not evidenced yet |
| MCP | New staging-only MCP_API_KEY | Must be generated for staging |

Do not copy any environment variable value from the Production Render service. The Production variable names are documented in PRODUCTION_RUNBOOK.md; their values were not inspected.

## 2. Render service configuration (after isolation is proven)

- Repository: https://github.com/oveysamany98-ctrl/-oveixshow-ai
- Branch: feature/parisa-persian-tts
- Runtime: Python
- Build command: pip install -r requirements.txt
- Start command: python server.py
- Region: choose the closest supported region to the staging database after its location is known.
- Plan: use Free only if its resource limits are sufficient; do not upgrade without explicit approval.
- Auto-deploy: off for the first controlled validation, then enable only after a successful manual deploy and owner review.
- Public URL: do not share or configure Telegram webhook until the app has passed the basic boot and health checks.
- Health check: the Draft app now exposes /healthz as a minimal liveness endpoint (HTTP 200, {"ok": true}); it intentionally does not claim that Neon, B2, Telegram, or Gemini are ready. Configure Render's health-check path to /healthz only after the new endpoint's CI test passes.

## 3. Environment configuration

Use only values issued for the staging identities above:

- DATABASE_URL: staging Neon connection string.
- B2_APPLICATION_KEY, B2_KEY_ID, B2_BUCKET_NAME, B2_ENDPOINT_URL: staging bucket-scoped credentials and endpoint.
- TELEGRAM_BOT_TOKEN: staging-only bot token.
- MCP_API_KEY: newly generated staging-only secret.
- GEMINI_API_KEY, GEMINI_MODEL: only if script/SEO generation is part of the approved smoke; use a bounded key/quota and do not trigger paid image generation.
- DISABLE_MEDIA_WORKER=1: keep the embedded web-service worker disabled until an independently isolated worker is designed and approved.
- Do not set MEDIA_WORKER_ENABLED=true; do not run the scheduled one-task worker against Production data.

## 4. Pre-deploy gates

- [ ] Verify the staging Neon project ID and branch ID are different from Production.
- [ ] Verify the staging B2 bucket name and application-key scope; confirm it cannot access Production bucket objects.
- [ ] Verify the staging Telegram bot identity; confirm no Production bot token is used.
- [ ] Confirm staging-only Gemini and MCP credentials are stored as Render secrets and never committed to Git.
- [ ] Confirm the new Render service ID is distinct from the Production service ID srv-dco4d6uk1f9s73aiv1a0.
- [ ] Confirm the service branch is exactly feature/parisa-persian-tts.
- [ ] Confirm auto-deploy is disabled for the first deployment.
- [ ] Confirm the service does not have a production database, bucket, or Telegram token linked through an environment group.
- [x] Add a safe /healthz liveness route and a unit test; PR Checks passed the live HTTP response and confirmed unauthenticated MCP requests still receive HTTP 401 on tested code head 8dbebe2c999c3f92f5d5b31981a722531eb6b28c. Render's health-check path may be configured to /healthz on a future isolated staging service only.
- [ ] Keep media worker execution disabled.

## 5. Controlled validation order

1. Deploy the Draft commit to the isolated Render service.
2. Verify process boot and health endpoint without sending user media.
3. Verify Neon connection and schema initialization only against the staging project.
4. Verify B2 access using one uniquely named disposable object in the staging bucket; confirm exact HEAD/GET/hash and delete only that object.
5. Verify Telegram webhook registration using the staging bot only; send a harmless /start test from the owner account.
6. Verify owner authorization and private media upload using a synthetic, non-sensitive test file.
7. Verify the registered media object is owner-scoped and points only to the staging bucket/database.
8. Do not queue real assembly, narration, thumbnail, or image-generation tasks until each relevant paid/resource boundary is explicitly approved.
9. Upload the exact owner-approved logo-motion MP4 only after the staging media path is verified. Confirm MP4, 640×360, duration near 8.04 seconds, SHA-256, then register via staging /media → ثبت لوگوموشن.
10. Conduct one owner-supervised real-footage rehearsal, review audio, Persian captions, frame composition, and output on a phone. This is separate from synthetic CI success.

## 6. Rollback

- Stop/disable the staging service first; do not change the existing Production service.
- Remove only the staging bot webhook if it was registered, using the staging bot token.
- Preserve staging logs and test evidence for diagnosis.
- Delete only uniquely identified staging test objects and rows after confirming their staging resource IDs.
- Do not delete or alter Production resources as part of staging rollback.

## Current evidence

The latest code head 8dbebe2c999c3f92f5d5b31981a722531eb6b28c has 13/13 GitHub Actions workflow runs completed successfully, and all 13 latest-attempt jobs passed. This includes PR Checks for /healthz and MCP API-key protection, the full System Test, real CPU Parisa inference, TTS-to-video MP4 smoke, Telegram sandbox, PostgreSQL recovery, isolated B2 smoke, thumbnail validation, pronunciation experiments, human audition, model comparison, and delivery presets. The earlier intermediate PR Checks failure (run 52422826231) is superseded by successful current-head run 52423041720. Render inventory still shows only the main-bound Production Web Service and Preview Environments are off. Neon inventory shows only the Production project/branch. A separate staging B2 bucket and Telegram bot are unverified. Therefore the code-validation gate is green, but the isolated infrastructure gate remains blocked. CI success is not a live staging rehearsal.

## Latest Draft verification — exact PR head 2abba5f261a49943e9693e730369be203da67b9c (2026-12-29)

- PR #13 exact current head: `2abba5f261a49943e9693e730369be203da67b9c`; PR remains open, Draft, and unmerged.
- GitHub Actions returned 13 pull_request workflow runs for this exact SHA. All 13 runs are completed with conclusion `success`; their 13 latest-attempt jobs were also individually checked and each is completed with conclusion `success`.
- Run IDs: Isolated B2 Integration Smoke `52424138635`; Parisa TTS Adapter Validation `52424138770`; Parisa tiny-ava v2 Real CPU Smoke Test `52424138812`; Telegram Webhook Sandbox `52424138721`; Persian Thumbnail Validation `52424138653`; Persian Pronunciation Normalization Experiments `52424138661`; Oveixshow System Test `52424138802`; Parisa Human Audition — Warm Baseline `52424138663`; Oveixshow Pull Request Checks `52424138645`; PostgreSQL Worker Recovery Integration `52424138811`; Parisa TTS to Video End-to-End Smoke `52424138808`; Parisa tiny-ava v2 Delivery Presets `52424138709`; Parisa Persian TTS Model Comparison `52424138647`.
- PR Checks job `162167268758` passed all steps, including compile/import, FFmpeg narration/subtitle mux smoke, public `/healthz`, and MCP API-key protection.
- Compared with the previously validated code head `8dbebe2c999c3f92f5d5b31981a722531eb6b28c`, this head adds one documentation-only commit modifying this checklist (2 additions, 2 deletions); no application code or workflow changed. The 13/13 result above is nevertheless directly observed on the exact current PR head.
- Live staging remains NO-GO: Render inventory still contains only the existing Production service on `main`; Neon inventory contains only the Production project and `production` branch. Separate staging B2 bucket and Telegram bot/credentials remain unverified. Do not deploy Draft to the existing service or reuse Production credentials.
- No secrets were read or copied; no resource, paid service, webhook, worker, production setting, merge, or deployment was changed.


## Infrastructure recheck — 2026-12-29 (after owner Render screenshot)

- Rechecked PR #13: open, Draft, unmerged. Current head at this check: `03b552e9b2c567ce4a465642dd66950c4f8f8273`.
- Render still exposes exactly one service in the workspace: `srv-dco4d6uk1f9s73aiv1a0` (`-oveixshow-ai`). Its repository is this project, branch is `main`, auto-deploy is enabled on commit, plan is Free, and Preview Environments are off. The owner screenshot independently shows the Production service's Environment page with secret values masked.
- Neon still exposes exactly one project, `frosty-mud-95537732` (`my-neon-project`), with exactly one branch, `production` (`br-billowing-sunset-blac1dfz`). No separate staging project or branch is evidenced.
- Therefore no isolated staging deployment can safely be started. The existing Render service must not be repointed to the Draft branch, and none of its Production environment values may be copied. Separate staging B2 bucket/key, Telegram bot/token, Neon project/connection string, and staging-only MCP/Gemini credentials remain prerequisites.
- The current PR head's two commits after the last fully tested code head `2abba5f261a49943e9693e730369be203da67b9c` are documentation-only (`STAGING_DEPLOYMENT_CHECKLIST.md` and `PRODUCTION_RUNBOOK.md`). No fresh workflow run was returned for the current documentation-only head; the 13/13 successful CI evidence remains scoped to the tested code head `2abba5f...`.
- No environment variable values were viewed or changed; no service, database, bucket, bot, worker, webhook, paid resource, deployment, or merge was created or modified.


## Workflow safety and daily automation audit — 2026-12-29

- Reviewed `.github/workflows/daily.yml`: it is a scheduled/manual placeholder that only prints status text and the intended daily targets. It does not create scripts, queue media tasks, invoke Gemini, render videos, or deliver files. The daily production target is therefore documented, not operationally automated by this workflow.
- Reviewed `.github/workflows/media-worker.yml`: it has a 30-minute schedule and a manual dispatch input. Its processing job is conditionally gated by the repository Actions variable `MEDIA_WORKER_ENABLED == 'true'`; manual dispatch additionally requires `process_one_task == true`. If the gate is true and all required Actions secrets exist, the scheduled job can process one task using the configured database, B2 and Telegram credentials.
- The connected GitHub read interface does not expose repository Actions variable values or secret values. The current value of `MEDIA_WORKER_ENABLED` and presence of worker secrets were not verified. Do not infer that the worker is disabled from the Render screenshot; the GitHub Actions gate is separate from Render environment variables.
- No workflow was dispatched, no schedule was edited, no Actions variable/secret was changed, and no worker task was started. Before any future staging execution, the worker must be isolated to staging-only credentials and an explicitly controlled staging gate; Production workflow_dispatch must not be used for staging.
- The `daily.yml` placeholder is not counted as a completed daily production pipeline. A true end-to-end daily workflow remains pending isolated staging validation and implementation of orchestration beyond the current echo-only job.


## Extended workflow and delivery-path audit — 2026-12-29

### Confirmed workflow behavior
- `.github/workflows/daily.yml` is a scheduled/manual placeholder only. Its job prints informational text; it does not invoke the Telegram bot, create production tasks, call the script generator, render, or deliver. The daily target of two long videos and two Shorts is a policy target, not a verified automated daily capability.
- `.github/workflows/media-worker.yml` is the only scheduled task processor reviewed. It runs at most one task per scheduled invocation and is gated by `vars.MEDIA_WORKER_ENABLED == 'true'`. The gate value cannot be read through the current GitHub connection, so its live state remains UNKNOWN. The manual path also requires `process_one_task=true`.
- `worker.py` orphan scanning is separately opt-in with `MEDIA_B2_ORPHAN_SCAN_ENABLED=true`; destructive deletion is separately opt-in with `MEDIA_B2_ORPHAN_CLEANUP_ENABLED=true`. No such values were inspected or changed.
- `tests/b2_integration_smoke.py` writes, reads, and deletes exactly one uniquely named object under `integration-tests/telegram-neon-b2/gha-<run>-<attempt>/smoke.txt`. The workflow receives B2 credentials from GitHub Actions secrets on PR #13. The test verifies object-level integrity but does not prove that the configured bucket/key is staging-only. Do not rerun or expand this integration test until the bucket identity and restricted key are independently confirmed as staging resources.
- TTS, subtitle, thumbnail, video E2E, Telegram sandbox, and PostgreSQL recovery workflows are test/audition workflows. They are not the production daily orchestration. The optional commercial Cilla comparison is explicitly gated by a manual boolean and was not dispatched.
- Shorts planning is deterministic ranking of owner-supplied candidate ranges. It does not discover semantic highlights automatically; the current MVP correctly defers that capability and requires owner-reviewed ranges.
- Media QC modules implement structural stream/duration/audio/black-frame checks, but synthetic CI and automated QC do not replace playback and human review of real long-form and Shorts outputs.

### Additional hard release blockers
1. Daily orchestration is not implemented; the echo-only daily manager must not be represented as an operational production pipeline.
2. GitHub Actions worker gate state is unverified; no assumption of disabled/enabled is permitted.
3. B2 smoke test credential-to-bucket isolation is unverified. Its one-object write/delete behavior must be treated as potentially touching the configured production bucket until proven otherwise.
4. No isolated staging resource set has been evidenced (Render, Neon, B2, Telegram).
5. No real-media staging rehearsal or owner playback acceptance has been completed.
6. Parisa sample 3 remains evaluation-only; no final voice approval or production default change.
7. The exact logo MP4 is in the ChatGPT Library and is not yet registered in private staging B2.

### Actions intentionally not taken
- No workflow dispatch, scheduled job, B2 integration test, live Telegram request, database mutation, upload, deletion, render, TTS audition, paid API request, deployment, worker activation, secret change, or merge was initiated during this audit.


## Telegram and upload security review — 2026-12-29

### Controls confirmed in source
- MCP HTTP endpoints require the configured API key using constant-time comparison; /healthz, Telegram webhook, and /media/* routes are intentionally exempt.
- Telegram webhook requests validate the Telegram secret-token header using constant-time comparison before parsing the update.
- Group/channel messages are rejected for private owner operations; owner access requires the same private chat and matching Telegram user/chat IDs.
- Telegram update receipts are persisted with a lease to avoid duplicate processing when Telegram retries an update.
- Media upload URLs use 32-byte URL-safe random bearer tokens; only token hashes are stored, tokens expire after 30 minutes, and successful completion is single-use.
- Upload completion checks the exact presigned object key and expected size, then checks actual B2 object size before registering the media object and production job.
- /media/* routes do not use MCP API-key middleware, so the upload token is the bearer authorization. Keep these tokens out of logs, analytics, screenshots, and public messages.

### Bootstrap security issue requiring explicit staging setup
- In telegram_webhook_impl, when the telegram_owner table is empty, the first private user who sends /start can claim the singleton owner row. Existing owner checks protect the bot after the row is populated, but first-claim ownership is not pre-authorized by a configured Telegram user ID.
- This behavior may be acceptable for a controlled first-run setup, but it is not safe to expose a fresh staging bot publicly before the intended owner row is provisioned.
- Staging must therefore be bootstrapped with the intended owner's Telegram user ID and chat ID before enabling the webhook or distributing the bot username. Verify the row through an authorized, non-secret admin path; do not ask the owner to send /start first on a publicly reachable unclaimed bot.
- Do not change Production owner data or webhook settings as part of this staging work. A future code hardening change should replace first-come claim with an explicit allowlisted bootstrap mechanism and add race-condition tests before release.

### Review outcome
- No source code was changed as part of this security review because safely changing owner bootstrap requires a deliberate migration/compatibility path and tests against existing installations.
- No live webhook, upload route, B2 object, or database was exercised.


## Owner-bootstrap hardening implemented — 2026-12-29

- Replaced first-private-visitor ownership of an empty Telegram bot with an explicit bootstrap allowlist. The first /start can claim an empty owner row only when both TELEGRAM_OWNER_USER_ID and TELEGRAM_OWNER_CHAT_ID are configured and exactly match the sender and private chat.
- Existing installations with an already-populated telegram_owner row continue to use the existing owner check; no existing owner row is rewritten by this change.
- If either bootstrap setting is absent, malformed, or mismatched, the new bot remains unclaimed and the visitor is denied. This is intentional fail-closed behavior.
- Added unit coverage for matching, missing, malformed, and mismatched bootstrap identities, plus a source-level assertion that the webhook uses the configured allowlist.
- Required staging setup: provision both values through the staging secret/config channel before exposing the staging bot. Never add real Telegram IDs or credentials to repository files or commit messages.
- Source and tests changed in commits 32e2fff5fedc9e7e1ba9b2047f0982b3632e37b3 and 50176a5b54323a468052806647db696d23feae1f. The latest head currently has no returned Actions run; these tests are added but are not yet represented as CI-passed.


## Queue, lease, and recovery source audit — 2026-12-29

- Queue claim uses a single PostgreSQL transaction with `FOR UPDATE SKIP LOCKED`, only claims due `queued` rows below `max_attempts`, increments attempts, and assigns a fresh UUID lease token.
- Every task state transition and output checkpoint is fenced by the current lease token. A stale worker cannot finish or overwrite a task after another worker has reclaimed it.
- The active task heartbeat refreshes `locked_at` every 30 seconds. Stale recovery only reclaims `running` rows whose last lock is older than five minutes.
- Generic tasks have two attempts; `render_shorts` has one attempt to avoid rerendering an already completed Short batch. Queued retries use exponential backoff (30 seconds for the first retry, capped at eight minutes by the formula).
- If an EDL intermediate or any partial Shorts output was already persisted, stale recovery marks the task failed and exposes the saved media rather than blindly rerendering and duplicating it. Assemble/mux output ledger checkpoints allow the replacement worker to resume from a committed output.
- The standalone worker's `--once` mode claims at most one task and exits; the GitHub scheduled workflow is not an always-on queue consumer. The repository's scheduled `daily.yml` remains an informational placeholder, not daily production orchestration.
- Telegram completion notifications are best-effort: delivery failures are logged, but do not roll back an already committed media result. Owner can recover saved outputs from `/media` and task status from `/queue`.
- Source review only. No queue row was created, no task was claimed, no heartbeat or recovery SQL was executed against any database, and no worker was started.

### Remaining operational constraints
- No persistent worker host/service has been evidenced. The GitHub Actions one-task runner is not a guarantee of immediate execution or daily throughput.
- TTS model/G2P assets require persistent worker storage via `PARISA_TTS_MODEL_DIR`; no isolated staging worker with that path has been provisioned or verified.
- End-to-end real-media rehearsal still requires isolated staging Render/Neon/B2/Telegram identities, the exact approved logo-motion asset registered in staging, and human review of actual MP4 outputs.


## Latest safe continuation — 2026-12-29

- Rechecked PR #13 at head `efdc7adf3d9895accb1428e3d057ac73f51a3818`: it remains open, Draft, and unmerged. The 13 successful workflow runs previously verified belong to head `9471f91cd42d07c584c2599be1a4da1a2f55f6e1`; there are no pull_request workflow runs yet for the newer safety commits. Do not transfer the earlier CI result to this newer head.
- Rechecked Render and Neon inventories: the workspace still has only the existing Production web service `srv-dco4d6uk1f9s73aiv1a0` on `main`; Neon still has only project `frosty-mud-95537732` and its `production` branch. No staging resources were created.
- Identified and closed an unsafe automation path: the B2 integration smoke workflow previously ran automatically on PR updates using repository B2 secrets, despite the bucket identity not being proven staging-only. It is now manual-dispatch-only, requires `B2_STAGING_SMOKE_ENABLED=true`, a non-empty `B2_STAGING_BUCKET_NAME`, and an explicit `confirm_staging_only=true` dispatch input. The test itself refuses to connect unless the secret bucket name exactly matches the separately configured staging bucket variable.
- The B2 smoke workflow was not dispatched and no B2 request was made. Existing historical B2 workflow success is evidence only that the prior test completed; it does not prove the old credentials were staging-scoped.
- No secrets or variable values were read, created, or changed. No Render/Neon/B2/Telegram resource, worker, webhook, paid API, Production setting, deployment, or merge was changed.
- The latest safety commits require fresh CI validation. A fresh CI result for the latest head is still pending; do not claim the B2 gating change is CI-passed until GitHub reports it.


## B2 guard CI wiring — 2026-12-29

- The B2 smoke workflow now has a pull-request-only validation job that installs boto3, compiles the smoke script, and runs unit tests proving a missing or mismatched staging bucket name is rejected before any S3 client is created. This PR job has no B2 secrets and makes no network request.
- The actual B2 object smoke remains workflow_dispatch-only and additionally requires `B2_STAGING_SMOKE_ENABLED=true`, a non-empty `B2_STAGING_BUCKET_NAME`, and explicit `confirm_staging_only=true`. The smoke script compares the secret bucket name to that independently configured expected staging name before constructing the S3 client.
- Latest PR head at this documentation update: `284fd866272b82e481d9d43a4858fb9f0abfe74f`. GitHub has not returned a pull_request or push workflow run for this head yet. The 13/13 success evidence remains scoped to the earlier head `9471f91cd42d07c584c2599be1a4da1a2f55f6e1`; do not call the newer safety changes CI-passed.
- No B2 workflow_dispatch was issued. No B2 network call, secret read, variable change, resource creation, deployment, worker activation, webhook change, or merge occurred.
