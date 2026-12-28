import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from parisa_identity_provider import evaluate_parisa_video_identity


class ParisaIdentityProviderTests(unittest.TestCase):
    def test_missing_model_paths_fail_closed_without_loading_opencv(self):
        with patch.dict(os.environ, {
            "PARISA_YUNET_MODEL_PATH": "",
            "PARISA_SFACE_MODEL_PATH": "",
        }, clear=False):
            result = evaluate_parisa_video_identity("reference.jpg", "clip.mp4")
        self.assertFalse(result["accepted"])
        self.assertEqual(result["code"], "identity_provider_unavailable")

    def test_missing_model_files_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {
                "PARISA_YUNET_MODEL_PATH": str(Path(directory) / "missing-yunet.onnx"),
                "PARISA_SFACE_MODEL_PATH": str(Path(directory) / "missing-sface.onnx"),
            }, clear=False):
                result = evaluate_parisa_video_identity("reference.jpg", "clip.mp4")
        self.assertFalse(result["accepted"])
        self.assertEqual(result["status"], "blocked")

    def test_sample_limit_is_validated(self):
        with self.assertRaises(ValueError):
            evaluate_parisa_video_identity("reference.jpg", "clip.mp4", max_samples=2)


if __name__ == "__main__":
    unittest.main()
