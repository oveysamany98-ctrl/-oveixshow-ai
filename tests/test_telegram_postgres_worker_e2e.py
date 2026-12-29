"""End-to-end Telegram -> real PostgreSQL queue -> worker -> simulated B2 delivery.

The only external services replaced here are Telegram's HTTP API and B2 object
storage. PostgreSQL is the real PostgreSQL 16 service started by the CI job;
the actual webhook, queue claims, worker loop, FFmpeg assembly, output ledger,
and completion notification code run unchanged.
"""
import asyncio
import os
import shutil
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

import imageio_ffmpeg
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

import server
import worker


class MemoryB2:
    def __init__(self, source_path):
        self.source_path = Path(source_path)
        self.objects = {}
        self.downloads = []
        self.uploads = []

    def download_file(self, bucket, object_key, destination):
        if object_key != "integration/source.mp4":
            raise AssertionError("Unexpected B2 source key: " + object_key)
        self.downloads.append((bucket, object_key))
        shutil.copyfile(self.source_path, destination)

    def upload_file(self, filename, bucket, object_key, ExtraArgs=None):
        payload = Path(filename).read_bytes()
        self.objects[object_key] = {
            "bytes": payload,
            "bucket": bucket,
            "content_type": (ExtraArgs or {}).get("ContentType"),
        }
        self.uploads.append(object_key)


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL is required for real PostgreSQL integration")
class TelegramPostgresWorkerE2ETests(unittest.TestCase):
    USER_ID = 731002
    CHAT_ID = 731002
    TOKEN = "integration-test-token-not-a-real-secret"

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="oveixshow-e2e-")
        cls.source_path = Path(cls.temp_dir.name) / "source.mp4"
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        completed = subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=blue:s=320x320:d=1:r=30",
                "-an", "-c:v", "libx264", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(cls.source_path),
            ],
            capture_output=True, text=True, timeout=60, check=False,
        )
        if completed.returncode != 0 or not cls.source_path.is_file():
            raise RuntimeError("Could not create synthetic FFmpeg source: " + (completed.stderr or "")[-1000:])

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def setUp(self):
        server.ensure_schema_sync()
        self.suffix = uuid.uuid4().hex
        self.update_id = int(uuid.uuid4().int % 8_000_000_000) + 1_000_000_000
        self.source_ids = []
        self.task_ids = []
        self.receipt_ids = [self.update_id, self.update_id + 1]
        self.previous_owner = None
        with server.connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT user_id, chat_id FROM telegram_owner WHERE singleton=TRUE")
                self.previous_owner = cur.fetchone()
                cur.execute(
                    """INSERT INTO telegram_owner (singleton, user_id, chat_id)
                       VALUES (TRUE, %s, %s)
                       ON CONFLICT (singleton) DO UPDATE
                       SET user_id=EXCLUDED.user_id, chat_id=EXCLUDED.chat_id""",
                    (self.USER_ID, self.CHAT_ID),
                )
                cur.execute(
                    """INSERT INTO media_objects
                       (user_id, chat_id, object_key, file_name, file_size, content_type)
                       VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
                    (self.USER_ID, self.CHAT_ID, "integration/source.mp4",
                     "synthetic-source.mp4", self.source_path.stat().st_size, "video/mp4"),
                )
                self.source_id = int(cur.fetchone()["id"])
                self.source_ids.append(self.source_id)

        self.storage = MemoryB2(self.source_path)
        self.telegram_calls = []
        self.app = Starlette(routes=[
            Route("/telegram/webhook", server.telegram_webhook, methods=["POST"])
        ])
        self.client = TestClient(self.app)
        self.env = patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": self.TOKEN,
                "MEDIA_WORKER_ENABLED": "false",
                "DISABLE_MEDIA_WORKER": "1",
            },
            clear=False,
        )
        self.env.start()
        self.addCleanup(self.env.stop)

    async def capture_telegram_call(self, method, payload, timeout=20):
        self.telegram_calls.append((method, payload))
        return {"message_id": len(self.telegram_calls)}

    def post_command(self, update_id, user_id, chat_id, text):
        update = {
            "update_id": update_id,
            "message": {
                "message_id": 1,
                "from": {"id": user_id, "is_bot": False},
                "chat": {"id": chat_id, "type": "private"},
                "text": text,
            },
        }
        return self.client.post(
            "/telegram/webhook",
            json=update,
            headers={
                "x-telegram-bot-api-secret-token": server.telegram_secret(self.TOKEN)
            },
        )

    def tearDown(self):
        with server.connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id FROM media_processing_tasks WHERE user_id=%s AND chat_id=%s AND payload->>'integration_test'=%s",
                    (self.USER_ID, self.CHAT_ID, self.suffix),
                )
                self.task_ids.extend(int(row["id"]) for row in cur.fetchall())
                if self.task_ids:
                    cur.execute(
                        "DELETE FROM media_task_outputs WHERE task_id=ANY(%s)",
                        (self.task_ids,),
                    )
                    cur.execute(
                        "DELETE FROM media_processing_tasks WHERE id=ANY(%s)",
                        (self.task_ids,),
                    )
                if self.source_ids:
                    cur.execute(
                        "DELETE FROM production_jobs WHERE media_object_id=ANY(%s)",
                        (self.source_ids,),
                    )
                    cur.execute(
                        "DELETE FROM media_objects WHERE id=ANY(%s)",
                        (self.source_ids,),
                    )
                cur.execute(
                    "DELETE FROM telegram_update_receipts WHERE update_id=ANY(%s)",
                    (self.receipt_ids,),
                )
                if self.previous_owner:
                    cur.execute(
                        """UPDATE telegram_owner SET user_id=%s, chat_id=%s
                           WHERE singleton=TRUE""",
                        (self.previous_owner["user_id"], self.previous_owner["chat_id"]),
                    )
                else:
                    cur.execute(
                        "DELETE FROM telegram_owner WHERE singleton=TRUE AND user_id=%s AND chat_id=%s",
                        (self.USER_ID, self.CHAT_ID),
                    )

    def test_real_postgres_telegram_queue_worker_and_simulated_b2_delivery(self):
        # Real webhook and receipt table: duplicate Telegram delivery must enqueue once.
        with patch.object(server, "telegram_call", new=AsyncMock(side_effect=self.capture_telegram_call)):
            response = self.post_command(
                self.update_id, self.USER_ID, self.CHAT_ID, f"/assemble {self.source_id}"
            )
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json().get("ok"))
            duplicate = self.post_command(
                self.update_id, self.USER_ID, self.CHAT_ID, f"/assemble {self.source_id}"
            )
            self.assertEqual(duplicate.status_code, 200)
            self.assertTrue(duplicate.json().get("duplicate"))

            # A different private user must not be able to enqueue work for the owner.
            denied = self.post_command(
                self.update_id + 1, self.USER_ID + 99, self.CHAT_ID + 99,
                f"/assemble {self.source_id}",
            )
            self.assertEqual(denied.status_code, 200)

        with server.connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT id, task_type, status, payload FROM media_processing_tasks
                       WHERE user_id=%s AND chat_id=%s AND payload->>'media_ids' IS NOT NULL
                       ORDER BY id DESC LIMIT 5""",
                    (self.USER_ID, self.CHAT_ID),
                )
                queued = cur.fetchall()
                cur.execute(
                    "SELECT status FROM telegram_update_receipts WHERE update_id=%s",
                    (self.update_id,),
                )
                receipt = cur.fetchone()
        self.assertEqual(len(queued), 1)
        task_id = int(queued[0]["id"])
        self.task_ids.append(task_id)
        self.assertEqual(queued[0]["task_type"], "assemble")
        self.assertEqual(queued[0]["status"], "queued")
        self.assertEqual(queued[0]["payload"]["media_ids"], [self.source_id])
        self.assertEqual(receipt["status"], "completed")

        # Run the real one-shot worker and real FFmpeg assembly. Only B2 and
        # Telegram network boundaries are replaced with deterministic fakes.
        with patch.object(server, "b2_storage_client", return_value=(self.storage, "integration-bucket")), \
             patch.object(server, "telegram_call", new=AsyncMock(side_effect=self.capture_telegram_call)):
            asyncio.run(worker.run_worker(once=True))

        with server.connect_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT status, result FROM media_processing_tasks WHERE id=%s",
                    (task_id,),
                )
                completed_task = cur.fetchone()
                cur.execute(
                    """SELECT o.media_object_id, o.object_key, m.file_size, m.content_type
                       FROM media_task_outputs o
                       JOIN media_objects m ON m.id=o.media_object_id
                       WHERE o.task_id=%s AND o.stage='assemble' AND o.output_index=0""",
                    (task_id,),
                )
                output = cur.fetchone()
                cur.execute(
                    "SELECT COUNT(*) AS n FROM production_jobs WHERE media_object_id=%s",
                    (output["media_object_id"],) if output else (0,),
                )
                jobs = int(cur.fetchone()["n"])

        self.assertEqual(completed_task["status"], "completed")
        self.assertTrue(completed_task["result"]["success"])
        self.assertEqual(int(completed_task["result"]["output_media_id"]), int(output["media_object_id"]))
        self.assertEqual(output["content_type"], "video/mp4")
        self.assertGreater(int(output["file_size"]), 0)
        self.assertEqual(jobs, 1)
        self.assertEqual(len(self.storage.downloads), 1)
        self.assertEqual(len(self.storage.uploads), 1)
        self.assertIn(output["object_key"], self.storage.objects)
        self.assertGreater(len(self.storage.objects[output["object_key"]]["bytes"]), 0)
        self.assertEqual(
            self.storage.objects[output["object_key"]]["content_type"], "video/mp4"
        )
        self.assertTrue(
            any(
                method == "sendMessage" and f"#{task_id}" in payload.get("text", "")
                for method, payload in self.telegram_calls
            ),
            "Worker completion must notify the simulated Telegram API.",
        )


if __name__ == "__main__":
    unittest.main()
