import os
import unittest
from unittest.mock import patch

import boto3
import server


class NeonStorageBackendTest(unittest.TestCase):
    def neon_env(self):
        return {
            "STORAGE_BACKEND": "neon",
            "AWS_ENDPOINT_URL_S3": "https://br-misty-band-bl5jpva2.storage.c-17.us-east-1.aws.neon.tech",
            "AWS_ACCESS_KEY_ID": "test-neon-access",
            "AWS_SECRET_ACCESS_KEY": "test-neon-secret",
            "AWS_REGION": "us-east-1",
            "STAGING_MEDIA_BUCKET": "oveixshow-staging-media",
            # Deliberately conflicting B2 values: Neon mode must ignore them.
            "B2_ENDPOINT_URL": "https://s3.example.backblazeb2.com",
            "B2_KEY_ID": "must-not-be-used",
            "B2_APPLICATION_KEY": "must-not-be-used",
            "B2_BUCKET_NAME": "production-bucket-must-not-be-used",
        }

    def test_neon_backend_uses_only_staging_credentials_and_path_style(self):
        expected = object()
        with patch.dict(os.environ, self.neon_env(), clear=True):
            with patch.object(boto3, "client", return_value=expected) as factory:
                client, bucket = server.b2_storage_client()

        self.assertIs(client, expected)
        self.assertEqual(bucket, "oveixshow-staging-media")
        kwargs = factory.call_args.kwargs
        self.assertEqual(kwargs["endpoint_url"], self.neon_env()["AWS_ENDPOINT_URL_S3"])
        self.assertEqual(kwargs["aws_access_key_id"], "test-neon-access")
        self.assertEqual(kwargs["aws_secret_access_key"], "test-neon-secret")
        self.assertEqual(kwargs["region_name"], "us-east-1")
        self.assertEqual(kwargs["config"].signature_version, "s3v4")
        self.assertEqual(kwargs["config"].s3, {"addressing_style": "path"})

    def test_neon_backend_fails_closed_when_staging_bucket_missing(self):
        env = self.neon_env()
        env.pop("STAGING_MEDIA_BUCKET")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Neon staging Object Storage is not configured"):
                server.b2_storage_client()

    def test_neon_backend_rejects_non_neon_endpoint(self):
        env = self.neon_env()
        env["AWS_ENDPOINT_URL_S3"] = "https://s3.us-east-005.backblazeb2.com"
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Neon branch storage endpoint"):
                server.b2_storage_client()

    def test_neon_backend_rejects_region_mismatch(self):
        env = self.neon_env()
        env["AWS_REGION"] = "us-west-2"
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "AWS_REGION must match"):
                server.b2_storage_client()

    def test_neon_backend_fails_closed_when_access_key_missing(self):
        env = self.neon_env()
        env.pop("AWS_ACCESS_KEY_ID")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Neon staging Object Storage is not configured"):
                server.b2_storage_client()

    def test_neon_backend_fails_closed_when_secret_key_missing(self):
        env = self.neon_env()
        env.pop("AWS_SECRET_ACCESS_KEY")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Neon staging Object Storage is not configured"):
                server.b2_storage_client()

    def test_neon_backend_never_falls_back_to_generic_s3(self):
        env = self.neon_env()
        env.pop("AWS_ACCESS_KEY_ID")
        env.update({
            "S3_ENDPOINT_URL": "https://other-storage.example.test",
            "S3_ACCESS_KEY_ID": "generic-access",
            "S3_SECRET_ACCESS_KEY": "generic-secret",
            "S3_BUCKET_NAME": "other-bucket",
            "S3_REGION": "us-east-1",
        })
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Neon staging Object Storage is not configured"):
                server.b2_storage_client()

    def test_neon_backend_rejects_invalid_bucket_name(self):
        env = self.neon_env()
        env["STAGING_MEDIA_BUCKET"] = "bad_bucket_name"
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "valid bucket name"):
                server.b2_storage_client()

    def test_unknown_backend_fails_closed(self):
        with patch.dict(os.environ, {"STORAGE_BACKEND": "unknown"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "STORAGE_BACKEND"):
                server.b2_storage_client()


if __name__ == "__main__":
    unittest.main()
