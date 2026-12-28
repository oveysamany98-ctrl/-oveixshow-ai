"""Standalone Oveixshow media worker.

Run this process on a separate Linux worker host, not inside the Render web
service. It consumes the existing PostgreSQL queue and stores media in B2.
Only one worker process should be enabled for the initial low-resource setup.
"""
import argparse
import asyncio
import logging
import os
import signal

import server


POLL_SECONDS = max(1, int(os.environ.get("MEDIA_WORKER_POLL_SECONDS", "3")))
RECOVERY_INTERVAL_SECONDS = max(
    60, int(os.environ.get("MEDIA_WORKER_RECOVERY_SECONDS", "60"))
)
B2_ORPHAN_SCAN_ENABLED = os.environ.get("MEDIA_B2_ORPHAN_SCAN_ENABLED", "").strip().lower() == "true"
B2_ORPHAN_SCAN_INTERVAL_SECONDS = max(
    3600, int(os.environ.get("MEDIA_B2_ORPHAN_SCAN_INTERVAL_SECONDS", "86400"))
)


async def run_worker(once=False):
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(message)s",
    )
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except (NotImplementedError, RuntimeError):
            # Some test and non-POSIX environments do not support signal handlers.
            pass

    mode = "one-shot" if once else "continuous"
    logging.info("Oveixshow standalone media worker starting (%s mode).", mode)
    await asyncio.to_thread(server.ensure_schema_sync)
    recovered = await asyncio.to_thread(server.recover_stale_media_tasks_sync)
    logging.info("Startup recovery complete; recovered=%s", recovered)

    next_recovery = loop.time() + RECOVERY_INTERVAL_SECONDS
    next_orphan_scan = loop.time() if B2_ORPHAN_SCAN_ENABLED else float("inf")
    while not stop_event.is_set():
        try:
            if loop.time() >= next_recovery:
                recovered = await asyncio.to_thread(
                    server.recover_stale_media_tasks_sync
                )
                if recovered:
                    logging.warning("Recovered stale media tasks: %s", recovered)
                next_recovery = loop.time() + RECOVERY_INTERVAL_SECONDS

            if loop.time() >= next_orphan_scan:
                try:
                    cleanup_enabled = os.environ.get(
                        "MEDIA_B2_ORPHAN_CLEANUP_ENABLED", ""
                    ).strip().lower() == "true"
                    report = await asyncio.to_thread(
                        server.reconcile_b2_orphan_objects_sync,
                        dry_run=not cleanup_enabled,
                    )
                    logging.info(
                        "B2 orphan reconciliation: dry_run=%s scanned=%s candidates=%s deleted=%s success=%s",
                        report.get("dry_run"),
                        report.get("scanned_objects"),
                        report.get("candidate_count"),
                        report.get("deleted_count"),
                        report.get("success"),
                    )
                except Exception:
                    logging.exception("B2 orphan reconciliation failed; no worker tasks were affected.")
                next_orphan_scan = loop.time() + B2_ORPHAN_SCAN_INTERVAL_SECONDS

            task = await asyncio.to_thread(server.claim_media_task_sync)
            if task:
                logging.info(
                    "Claimed media task id=%s type=%s attempt=%s",
                    task["id"],
                    task["task_type"],
                    task["attempts"],
                )
                await server.process_media_task(task)
                if once:
                    break
            elif once:
                logging.info("One-shot worker found no queued task; exiting.")
                break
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
            if once:
                raise
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass

    logging.info("Worker stopped cleanly.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Oveixshow media queue worker")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Claim and process at most one queued media task, then exit.",
    )
    args = parser.parse_args()
    asyncio.run(run_worker(once=args.once))
