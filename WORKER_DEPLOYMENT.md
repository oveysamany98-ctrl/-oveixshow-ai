# Standalone Media Worker

This worker is designed to move FFmpeg work off the Render web service while
keeping Telegram, MCP, and the existing PostgreSQL queue on Render.

## Current state

- `worker.py` is a separate process entrypoint.
- It consumes the existing `media_processing_tasks` table using PostgreSQL
  `FOR UPDATE SKIP LOCKED`.
- Only one worker process should be run initially. The queue supports safe
  claiming, but the first production rollout is intentionally serial.
- The worker reuses the existing assembly/mux functions, B2 storage, task
  heartbeat, bounded retry logic, and Telegram notifications.
- The worker does not publish to YouTube.

## Required environment

Configure these values in the worker host's secret/environment manager.
Never commit credentials to Git:

- `DATABASE_URL`
- `B2_ENDPOINT_URL`
- `B2_KEY_ID`
- `B2_APPLICATION_KEY`
- `B2_BUCKET_NAME`
- `TELEGRAM_BOT_TOKEN`

Optional:

- `MEDIA_WORKER_POLL_SECONDS=3`
- `MEDIA_WORKER_RECOVERY_SECONDS=60`
- `LOG_LEVEL=INFO`

The worker also imports `server.py`, so install the repository's full
`requirements.txt` and use a supported Python version. Persian subtitle burn-in requires
an FFmpeg build with the `subtitles`/libass filter and the Noto Sans Arabic font family
(`fonts-noto-core` on Ubuntu); the one-task GitHub Actions workflow installs and verifies
these system packages before processing a task. If the font or libass filter is missing,
subtitle rendering fails closed instead of silently producing an unstyled export. To enable visible Parisa identity
QC on this worker, also install `requirements-face-qc.txt`; the GitHub Actions one-task
workflow installs the Python dependency files. The default Render web service does not install
OpenCV, so visible Parisa EDL segments fail closed there until the worker with this optional
dependency processes them. Voice-only intro mode remains unaffected.

## Install and smoke test on a Linux host

From the repository checkout:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
# Required only for visible Parisa identity QC:
python -m pip install -r requirements-face-qc.txt
python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
python -m py_compile server.py worker.py
```

The smoke test must print a usable FFmpeg executable path. Do not route real
production tasks to this host until this check passes.

## Run

```bash
. .venv/bin/activate
python -u worker.py
```

Run it under a process supervisor (for example, systemd) so it starts after
reboot and restarts after an unexpected exit. Keep exactly one worker instance
for the initial rollout.

## Safe cutover order

1. Provision and secure the separate Linux host.
2. Install the repository and dependencies; configure the environment values,
   but do not start the worker yet.
3. Deploy the web-service code that supports `DISABLE_MEDIA_WORKER`, then set
   `DISABLE_MEDIA_WORKER=1` on Render and redeploy. This deliberately pauses
   media processing while leaving queued tasks safely stored in PostgreSQL.
4. Start `worker.py` on the separate host and confirm its startup/recovery logs.
5. Submit one small test task and verify the output appears in B2, the new
   media row is registered in PostgreSQL, and Telegram reports completion.
6. Verify `/queue` reports completion. Only then treat the external worker
   as the active media processor.

Do not run the external worker alongside the old embedded Render worker during
the initial cutover: both can claim different tasks and increase total resource
use. If the external worker is stopped, tasks remain in PostgreSQL but pause
until a worker is available.

## Important limits

This separation removes FFmpeg from Render's 512 MB web instance; it does not
prove that every possible video can be processed. Start with one task at a
time, test representative source sizes and durations, and monitor memory,
disk, CPU, and processing time before increasing concurrency.

A free cloud VM is not a guaranteed capacity commitment. Check the provider's
current free-tier eligibility, region capacity, idle-instance policy, and
billing safeguards before relying on it. Do not create paid resources or
upgrade an account as part of this setup.

This worker supports silent rough-cut assembly, EDL rendering, narration/subtitle mux, and (on the Parisa Draft branch) automatic tiny-ava v2 narration from the linked Persian script during long-form EDL rendering. It is not yet the complete AI editing agent, and it does not yet automate daily Shorts scheduling, thumbnails, or the final SEO package. The Draft branch supports optional rights-gated background music, disabled unless an owner-verified license record is selected.


## GitHub Actions one-task runner (no always-on VM)

The repository also includes `.github/workflows/media-worker.yml`. This is the
preferred no-card pilot for the current public repository: GitHub-hosted
standard runners for public repositories are free, and the worker runs on a
fresh hosted Linux VM rather than the 512 MB Render instance.

The workflow is deliberately gated:

- A scheduled run is configured every 30 minutes, but GitHub runs scheduled
  workflows only from the repository's default branch. It therefore does not
  become active until this feature branch is merged into `main`.
- Manual runs from this feature branch require the
  `process_one_task=true` input. Leaving it false is a safe no-op.
- Each run claims and processes at most one queued task, then exits. The
  concurrency group prevents overlapping production worker runs.
- If required secrets are missing, the workflow skips processing and prints
  only the missing secret names, never secret values.

Before enabling this workflow, rotate credentials that were previously
exposed. Add the repository Actions variable `MEDIA_WORKER_ENABLED=false`
under Settings → Secrets and variables → Actions → Variables. The workflow
will not process tasks unless this variable is explicitly changed to `true`.
Then add these repository Actions secrets under
Settings → Secrets and variables → Actions:

- `DATABASE_URL` — the rotated Neon production connection string.
- `B2_ENDPOINT_URL` — the B2 S3 endpoint.
- `B2_KEY_ID` — a newly created, bucket-scoped B2 application key ID.
- `B2_APPLICATION_KEY` — the secret for that new B2 key.
- `B2_BUCKET_NAME` — the private media bucket name.
- `TELEGRAM_BOT_TOKEN` — the newly rotated Telegram bot token.

Never put secret values in source files, workflow YAML, issues, pull requests,
screenshots, or chat messages. The worker does not need `GEMINI_API_KEY` or
`MCP_API_KEY`.

### Safe rollout

1. Rotate the previously exposed Neon password, B2 application key, and
   Telegram bot token. Update Render's private environment values as needed.
2. Add the six rotated values above as GitHub Actions repository secrets.
3. Review and merge this PR only after credentials and secrets are ready. The
   workflow remains inactive while `MEDIA_WORKER_ENABLED` is false.
4. After the new Render code is deployed, set `DISABLE_MEDIA_WORKER=1` on the
   Render web service and redeploy it. Confirm the embedded Render worker has
   stopped before enabling the external worker.
5. Enqueue one small, known-good media task. Set the Actions variable
   `MEDIA_WORKER_ENABLED=true`, then manually run Actions → Oveixshow One-Task
   Media Worker with `process_one_task=true`. Verify the Actions log, B2 output,
   Neon task status, and Telegram notification.
6. After the smoke test succeeds, leave the variable true. The 30-minute
   schedule on `main` will then process at most one queued task per run.

Do not set `MEDIA_WORKER_ENABLED=true` until the Render embedded worker has
been disabled and redeployed. Never run both processors at the same time.
Do not reset failed tasks or enqueue production tasks as part of setup.

### Capacity and limitations

The current repository is public, so standard GitHub-hosted runners are free
for this workflow. Public standard Ubuntu runners currently provide 4 CPUs and
16 GB RAM; this is materially more headroom than Render Free's 512 MB. This
does not make GitHub Actions a persistent server: each run is temporary, the
schedule may be delayed, and each run handles only one task.

This moves the existing media tasks off Render and, in the Draft branch, adds cached CPU model assets for Parisa TTS. The worker's GitHub-hosted VM is ephemeral: the ONNX files are restored from an eviction-managed Actions cache or downloaded and checksum-verified on a cache miss. They are not stored on Render. The worker can now synthesize the linked script's intro and main narration, preserve the exact 8.04-second logo audio window, register the WAV in B2, and mux it into the rendered long-form MP4. This still does not implement the complete AI video editor or the daily two-long/two-Short pipeline.


## Parisa TTS in the Draft worker

The Draft branch's `.github/workflows/media-worker.yml` restores a cache keyed by
the pinned tiny-ava v2 model and Persian G2P asset identities. On a cache miss,
it downloads the three upstream ONNX files and verifies the tiny-ava SHA-256
and both G2P Git blob IDs before installing `requirements-tts.txt`. Each
one-task runner receives `PARISA_TTS_MODEL_DIR` plus the owner-approved Parisa profile (`brand_v_override`, speed 0.96, pitch shift
0.02, pitch range 1.12). This profile is configured in the gated worker but
does not enable the worker or authorize Production rollout. Sample 3 is the
owner-approved final Parisa voice profile; no further audition approval is
required. Real-media staging review and separate Production rollout gates remain.

The cache is eviction-managed and the runner is temporary; this is not a
permanent disk on Render. The workflow is gated by `MEDIA_WORKER_ENABLED == 'true'` and all required
repository secrets. Its scheduled trigger runs every 30 minutes on the
repository default branch; manual dispatch requires the explicit one-task input.
The Draft changes do not change the repository variable, trigger a production
task, or deploy either service.

The Telegram long-form draft-render action now requires a linked saved script.
It extracts only the spoken-script section, validates the intro/main split,
generates both speech segments, pads the intro to its EDL clip duration, inserts
the exact logo silence interval, uploads the composite WAV to owner-scoped B2
media, then runs the existing MP4 narration/subtitle mux. If the TTS assets are
not provisioned, the intro does not fit its video clip, or audio validation
fails, the worker stops with an explicit error and preserves the intermediate
video ID for recovery rather than claiming success.


## B2 orphan-object reconciliation (Draft)

The standalone worker includes a bounded reconciliation pass for app-owned
objects under only the `incoming/` and `outputs/` prefixes.

- It compares B2 objects against every `media_objects.object_key` and every
  non-expired upload token key in Neon.
- Only objects older than seven days are candidates. Registered objects,
  currently valid upload keys, recent objects, and all other bucket prefixes
  are protected.
- The scan must finish completely within its configured object cap before
  deletion is permitted. An incomplete listing or scan-limit overflow is
  fail-closed and deletes nothing.
- Enable periodic scanning with
  `MEDIA_B2_ORPHAN_SCAN_ENABLED=true`. It runs once at worker startup and then
  every 24 hours by default; the interval can be raised with
  `MEDIA_B2_ORPHAN_SCAN_INTERVAL_SECONDS` (minimum one hour).
- Scanning is dry-run by default. Actual deletion requires the separate,
  explicit `MEDIA_B2_ORPHAN_CLEANUP_ENABLED=true` flag. Each pass deletes at
  most 100 verified candidates; additional candidates remain for a later pass.
- Do not enable cleanup until reviewing dry-run candidate counts and confirming
  the B2 bucket contains only the application's expected data under those
  prefixes. No cleanup flags are enabled by this Draft change.

The reconciliation function is covered by mocked tests for registered and
active-upload protection, minimum age, prefix allowlisting, explicit deletion
opt-in, bounded deletion, and fail-closed behavior on incomplete listings.


## Worker lease fencing, retries, and Telegram idempotency

The Draft branch adds two independent fencing layers:

- Every media-task claim receives a fresh UUID `lease_token`. Heartbeats,
  final status writes, retry requeues, and the EDL intermediate-output
  checkpoint must present that exact token while the row is still
  `running`. Stale recovery clears the token before a task can be claimed
  again. A worker whose lease was reclaimed cannot refresh the new lease or
  overwrite the newer worker's result.
- Telegram webhook `update_id` values are stored in
  `telegram_update_receipts`. Completed duplicates are acknowledged without
  running the handler again. A concurrent in-progress duplicate receives
  HTTP 503 so Telegram can retry; an abandoned receipt can be reclaimed after
  30 minutes using a new UUID receipt lease. Completion and release are
  fenced to that receipt lease.

Media tasks continue to use bounded attempts (`max_attempts`) and stale
heartbeat recovery. Retry requeues set `available_at` and use bounded exponential
backoff starting at 30 seconds (30s, 60s, then capped at 8 minutes); the queue
claim query ignores tasks until `available_at` is reached, preventing a hot
failure loop. A task with a persisted EDL intermediate output or one or more individually
checkpointed Shorts is marked failed for manual recovery instead of being
rendered again. Each Shorts file registration and its task checkpoint share a
single Neon transaction, so a crash cannot leave a registered Short invisible
to stale-task recovery.

Assemble and mux use a task/lease-scoped B2 object key and one Neon transaction
to register the output media row, its production job, the unique
`media_task_outputs(task_id, stage, output_index)` checkpoint, and the task
result checkpoint. The unique task/stage/index key is the idempotency boundary:
repeated registration returns the same media and production-job IDs. If a worker
dies after that transaction but before marking the task completed, stale recovery
requeues the task; the next claim returns the saved result checkpoint and
the worker completes the task without rerendering or creating another media
row/job. Direct or repeated calls to the assemble/mux functions also verify the
current lease and read the unique stage checkpoint before any FFmpeg/B2 work. Each lease uses a distinct object
key so a stale worker cannot overwrite the replacement worker's B2 object. A
crash after B2 upload but before the Neon transaction can leave an unreferenced
attempt-specific object; it is not exposed as media and is eligible for the
existing age-gated orphan scan. The Telegram `/queue` command exposes committed
assemble/mux checkpoint outputs for download even if the task exhausts retries.
This is a cross-system recovery strategy, not a distributed exactly-once
transaction between B2 and Neon.

The `PostgreSQL Worker Recovery Integration` workflow starts an isolated
PostgreSQL 16 service and tests both assemble and mux checkpoint recovery by
running the actual queue claim, stale recovery, and `process_media_task` path.
It does not contact the production database, B2, Telegram, or enable a worker. A stale worker may
finish CPU work after losing its lease, but its database checkpoint and final
task write are rejected. Any storage object created before the fenced database
checkpoint can remain unreferenced and is handled by the separate B2 orphan
inventory process.

The webhook receipt ledger provides duplicate suppression, not a distributed
transaction across Telegram, Neon, and external side effects. A process crash
after an external side effect but before the receipt is marked completed can
still require operator review; retries are not claimed to be mathematically
exactly-once. The 30-minute reclaim window intentionally favors avoiding
concurrent duplicate processing over immediate recovery.

CI covers fresh claims, stale-token rejection, heartbeat fencing, abandoned
receipt reclaim, duplicate receipt suppression, and existing worker/webhook
integration paths. These changes do not activate a worker, change production
secrets, merge the Draft PR, or deploy the application.
