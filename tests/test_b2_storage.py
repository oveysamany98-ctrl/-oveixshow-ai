import os
import unittest
from unittest.mock import patch

import server


class B2StorageContractTest(unittest.TestCase):
    def test_missing_configuration_fails_closed(self):
        names = ("B2_ENDPOINT_URL", "B2_KEY_ID", "B2_APPLICATION_KEY", "B2_BUCKET_NAME")
        with patch.dict(os.environ, {name: "" for name in names}, clear=False):
            with self.assertRaisesRegex(RuntimeError, "Backblaze B2 storage is not configured"):
                server.b2_storage_client()

    def test_builds_s3_client_for_configured_bucket(self):
        import boto3
        expected = object()
        env = {
            "B2_ENDPOINT_URL": "https://s3.us-east-005.backblazeb2.com",
            "B2_KEY_ID": "test-key-id",
            "B2_APPLICATION_KEY": "test-secret",
            "B2_BUCKET_NAME": "oveixshow-media",
        }
        with patch.dict(os.environ, env, clear=False), patch.object(boto3, "client", return_value=expected) as factory:
            client, bucket = server.b2_storage_client()
        self.assertIs(client, expected)
        self.assertEqual(bucket, "oveixshow-media")
        factory.assert_called_once_with(
            "s3",
            endpoint_url="https://s3.us-east-005.backblazeb2.com",
            aws_access_key_id="test-key-id",
            aws_secret_access_key="test-secret",
            region_name="us-east-005",
        )

    def test_rejects_non_https_or_non_b2_endpoint(self):
        env = {
            "B2_ENDPOINT_URL": "http://example.com",
            "B2_KEY_ID": "test-key-id",
            "B2_APPLICATION_KEY": "test-secret",
            "B2_BUCKET_NAME": "oveixshow-media",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "HTTPS"):
                server.b2_storage_client()


if __name__ == "__main__":
    unittest.main()
