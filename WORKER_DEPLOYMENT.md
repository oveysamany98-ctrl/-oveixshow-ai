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
`requirements.txt` and use a supported Python version.

## Install and smoke test on a Linux host

From the repository checkout:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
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
2. Install the repository and dependencies; configure the environment values.
3. Start `worker.py` and confirm its startup/recovery logs.
4. Submit one small test task and verify the output appears in B2, the new
   media row is registered in PostgreSQL, and Telegram reports completion.
5. Only after the external worker has passed that test, set
   `DISABLE_MEDIA_WORKER=1` on the Render web service and redeploy it. This
   prevents Render and the external worker from competing for the same queue.
6. Verify a second test task and confirm `/queue` reports completion.

If the external worker is stopped, tasks remain in PostgreSQL, but they will
not be processed until a worker is available. Do not disable the Render worker
before the external worker has been proven operational.

## Important limits

This separation removes FFmpeg from Render's 512 MB web instance; it does not
prove that every possible video can be processed. Start with one task at a
time, test representative source sizes and durations, and monitor memory,
disk, CPU, and processing time before increasing concurrency.

A free cloud VM is not a guaranteed capacity commitment. Check the provider's
current free-tier eligibility, region capacity, idle-instance policy, and
billing safeguards before relying on it. Do not create paid resources or
upgrade an account as part of this setup.

This worker currently performs the existing silent rough-cut assembly and
narration/subtitle mux only. It is not yet the complete AI editing agent, and
it does not generate the two Shorts, voiceover, music, styled captions,
thumbnails, or final SEO package.
