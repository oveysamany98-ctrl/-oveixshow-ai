"""Unit tests for fail-closed B2 staging smoke guards; no network calls are made."""
import os
import unittest
from unittest.mock import patch

import tests.b2_integration_smoke as smoke


class B2IntegrationGuardTests(unittest.TestCase):
    def base_environment(self):
        return {
            "B2_ENDPOINT_URL": "https://s3.us-west-004.backblazeb2.com",
            "B2_KEY_ID": "test-key-id",
            "B2_APPLICATION_KEY": "test-application-key",
            "B2_BUCKET_NAME": "possibly-production-bucket",
            "EXPECTED_B2_BUCKET_NAME": "approved-staging-bucket",
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "1",
        }

    def test_mismatched_bucket_is_rejected_before_client_creation(self):
        with patch.dict(os.environ, self.base_environment(), clear=True):
            with patch.object(smoke.boto3, "client") as client:
                self.assertEqual(smoke.main(), 2)
                client.assert_not_called()

    def test_missing_expected_staging_bucket_is_rejected_before_client_creation(self):
        env = self.base_environment()
        env.pop("EXPECTED_B2_BUCKET_NAME")
        with patch.dict(os.environ, env, clear=True):
            with patch.object(smoke.boto3, "client") as client:
                self.assertEqual(smoke.main(), 2)
                client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
