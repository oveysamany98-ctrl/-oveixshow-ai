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

    def test_consistent_fake_video_frames_pass_through_provider(self):
        class FakeImage:
            shape = (320, 320, 3)
            size = 320 * 320 * 3

        class FakeFeature:
            def reshape(self, *_args):
                return [1.0, 0.0, 0.0]

        class FakeDetector:
            def setInputSize(self, _size):
                pass

            def detect(self, _image):
                return None, [[0, 0, 100, 100]]

        class FakeRecognizer:
            def alignCrop(self, image, _face):
                return image

            def feature(self, _aligned):
                return FakeFeature()

        class FakeCapture:
            def isOpened(self):
                return True

            def get(self, prop):
                return 30.0 if prop == 1 else 3

            def set(self, _prop, _value):
                return True

            def read(self):
                return True, FakeImage()

            def release(self):
                pass

        class FakeCV2:
            IMREAD_COLOR = 0
            CAP_PROP_FPS = 1
            CAP_PROP_FRAME_COUNT = 2
            CAP_PROP_POS_FRAMES = 3

            @staticmethod
            def imread(_path, _flag):
                return FakeImage()

            @staticmethod
            def VideoCapture(_path):
                return FakeCapture()

        with tempfile.TemporaryDirectory() as directory:
            reference = Path(directory) / "reference.jpg"
            video = Path(directory) / "clip.mp4"
            reference.write_bytes(b"reference")
            video.write_bytes(b"video")
            with patch(
                "parisa_identity_provider._load_backend",
                return_value=(FakeCV2, FakeDetector(), FakeRecognizer()),
            ):
                result = evaluate_parisa_video_identity(reference, video, max_samples=3)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["sample_count"], 3)
        self.assertEqual(result["provider"], "opencv_yunet_sface")

    def test_sample_limit_is_validated(self):
        with self.assertRaises(ValueError):
            evaluate_parisa_video_identity("reference.jpg", "clip.mp4", max_samples=2)


if __name__ == "__main__":
    unittest.main()
