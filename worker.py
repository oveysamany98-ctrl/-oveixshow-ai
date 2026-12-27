"""Standalone Oveixshow media worker.

Run this process on a separate Linux worker host, not inside the Render web
service. It consumes the existing PostgreSQL queue and stores media in B2.
Only one worker process should be enabled for the initial low-resource setup.
"""
import asyncio
import logging
import os
import signal

import server


POLL_SECONDS = max(1, int(os.environ.get("MEDIA_WORKER_POLL_SECONDS", "3")))
RECOVERY_INTERVAL_SECONDS = max(
    60, int(os.environ.get("MEDIA_WORKER_RECOVERY_SECONDS", "60"))
)


async def run_worker():
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(message)s",
    )
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            # Linux hosts support add_signal_handler; retain portability for tests.
            pass

    logging.info("Oveixshow standalone media worker starting.")
    await asyncio.to_thread(server.ensure_schema_sync)
    recovered = await asyncio.to_thread(server.recover_stale_media_tasks_sync)
    logging.info("Startup recovery complete; recovered=%s", recovered)

    next_recovery = loop.time() + RECOVERY_INTERVAL_SECONDS
    while not stop_event.is_set():
        try:
            if loop.time() >= next_recovery:
                recovered = await asyncio.to_thread(
                    server.recover_stale_media_tasks_sync
                )
                if recovered:
                    logging.warning("Recovered stale media tasks: %s", recovered)
                next_recovery = loop.time() + RECOVERY_INTERVAL_SECONDS

            task = await asyncio.to_thread(server.claim_media_task_sync)
            if task:
                logging.info(
                    "Claimed media task id=%s type=%s attempt=%s",
                    task["id"],
                    task["task_type"],
                    task["attempts"],
                )
                # process_media_task includes heartbeat, result persistence,
                # bounded retry handling, and Telegram owner notification.
                await server.process_media_task(task)
            else:
                try:
                    await asyncio.wait_for(
                        stop_event.wait(), timeout=POLL_SECONDS
                    )
                except asyncio.TimeoutError:
                    pass
        except asyncio.CancelledError:
            raise
        except Exception:
            logging.exception("Media worker loop error; retrying after 5 seconds.")
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass

    logging.info("Stop requested. Worker will exit after the current task.")


if __name__ == "__main__":
    asyncio.run(run_worker())
