import os
import unittest
from unittest.mock import patch

import server


class B2StorageContractTest(unittest.TestCase):
    def test_missing_configuration_fails_closed(self):
        names = (
            "S3_ENDPOINT_URL", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY",
            "S3_BUCKET_NAME", "S3_REGION", "B2_ENDPOINT_URL", "B2_KEY_ID",
            "B2_APPLICATION_KEY", "B2_BUCKET_NAME",
        )
        with patch.dict(os.environ, {name: "" for name in names}, clear=False):
            with self.assertRaisesRegex(RuntimeError, "Backblaze B2 storage is not configured"):
                server.b2_storage_client()

    def test_builds_s3_client_for_configured_b2_bucket(self):
        import boto3
        expected = object()
        env = {
            "S3_ENDPOINT_URL": "",
            "S3_ACCESS_KEY_ID": "",
            "S3_SECRET_ACCESS_KEY": "",
            "S3_BUCKET_NAME": "",
            "S3_REGION": "",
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

    def test_builds_path_style_client_for_generic_s3_storage(self):
        import boto3
        expected = object()
        env = {
            "S3_ENDPOINT_URL": "https://storage.example.test",
            "S3_ACCESS_KEY_ID": "staging-key",
            "S3_SECRET_ACCESS_KEY": "staging-secret",
            "S3_BUCKET_NAME": "oveixshow-staging-media",
            "S3_REGION": "us-east-1",
            "S3_FORCE_PATH_STYLE": "true",
            "B2_ENDPOINT_URL": "",
            "B2_KEY_ID": "",
            "B2_APPLICATION_KEY": "",
            "B2_BUCKET_NAME": "",
        }
        with patch.dict(os.environ, env, clear=False), patch.object(boto3, "client", return_value=expected) as factory:
            client, bucket = server.b2_storage_client()
        self.assertIs(client, expected)
        self.assertEqual(bucket, "oveixshow-staging-media")
        args, kwargs = factory.call_args
        self.assertEqual(args, ("s3",))
        self.assertEqual(kwargs["endpoint_url"], "https://storage.example.test")
        self.assertEqual(kwargs["aws_access_key_id"], "staging-key")
        self.assertEqual(kwargs["aws_secret_access_key"], "staging-secret")
        self.assertEqual(kwargs["region_name"], "us-east-1")
        self.assertEqual(kwargs["config"].s3["addressing_style"], "path")

    def test_generic_s3_rejects_endpoint_with_credentials_or_query(self):
        env = {
            "S3_ENDPOINT_URL": "https://user:pass@storage.example.test/?token=bad",
            "S3_ACCESS_KEY_ID": "staging-key",
            "S3_SECRET_ACCESS_KEY": "staging-secret",
            "S3_BUCKET_NAME": "oveixshow-staging-media",
            "S3_REGION": "us-east-1",
            "B2_ENDPOINT_URL": "",
            "B2_KEY_ID": "",
            "B2_APPLICATION_KEY": "",
            "B2_BUCKET_NAME": "",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "clean HTTPS"):
                server.b2_storage_client()

    def test_generic_s3_rejects_invalid_bucket_name(self):
        env = {
            "S3_ENDPOINT_URL": "https://storage.example.test",
            "S3_ACCESS_KEY_ID": "staging-key",
            "S3_SECRET_ACCESS_KEY": "staging-secret",
            "S3_BUCKET_NAME": "bad..bucket",
            "S3_REGION": "us-east-1",
            "B2_ENDPOINT_URL": "",
            "B2_KEY_ID": "",
            "B2_APPLICATION_KEY": "",
            "B2_BUCKET_NAME": "",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "valid bucket name"):
                server.b2_storage_client()

    def test_generic_s3_configuration_fails_closed_when_incomplete(self):
        env = {
            "S3_ENDPOINT_URL": "https://storage.example.test",
            "S3_ACCESS_KEY_ID": "staging-key",
            "S3_SECRET_ACCESS_KEY": "",
            "S3_BUCKET_NAME": "oveixshow-staging-media",
            "S3_REGION": "us-east-1",
            "B2_ENDPOINT_URL": "",
            "B2_KEY_ID": "",
            "B2_APPLICATION_KEY": "",
            "B2_BUCKET_NAME": "",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "configuration is incomplete"):
                server.b2_storage_client()

    def test_rejects_non_https_b2_endpoint(self):
        env = {
            "S3_ENDPOINT_URL": "",
            "S3_ACCESS_KEY_ID": "",
            "S3_SECRET_ACCESS_KEY": "",
            "S3_BUCKET_NAME": "",
            "S3_REGION": "",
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
