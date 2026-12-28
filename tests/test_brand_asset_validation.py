import ast
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "server.py"

from brand_asset_validation import (
    APPROVED_LOGO_MOTION_DURATION_SECONDS,
    validate_logo_motion_metadata,
)


class BrandAssetValidationTests(unittest.TestCase):
    def test_accepts_approved_eight_second_sixteen_nine_asset(self):
        self.assertIsNone(validate_logo_motion_metadata(8.04, 640, 360))
        self.assertIsNone(validate_logo_motion_metadata(8.14, 1920, 1080))
        self.assertEqual(APPROVED_LOGO_MOTION_DURATION_SECONDS, 8.04)

    def test_rejects_duration_outside_tolerance(self):
        for duration in (7.93, 8.15, float("nan"), float("inf")):
            with self.subTest(duration=duration):
                with self.assertRaises(ValueError):
                    validate_logo_motion_metadata(duration, 640, 360)

    def test_media_probe_parses_fractional_seconds(self):
        source = SERVER.read_text(encoding="utf-8")
        self.assertIn(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', source)

    def test_telegram_registration_and_worker_use_owner_scoped_asset_id(self):
        source = SERVER.read_text(encoding="utf-8")
        tree = ast.parse(source)
        functions = {
            node.name: node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        register = ast.get_source_segment(source, functions["register_brand_logo_motion"])
        queue = ast.get_source_segment(source, functions["queue_edit_render"])
        render = ast.get_source_segment(source, functions["render_edit_video_from_media"])
        worker = ast.get_source_segment(source, functions["process_media_task"])
        self.assertIn("telegram_owner WHERE singleton=TRUE", register)
        self.assertIn("validate_logo_motion_metadata", register)
        self.assertIn('"Audio:" not in stderr', register)
        self.assertIn('"Video:" not in stderr', register)
        self.assertIn("ON CONFLICT (user_id, chat_id, asset_type)", register)
        self.assertIn("brand_motion_media_id", queue)
        self.assertIn("brand_assets", queue)
        self.assertIn("brand_motion_media_id=0", render)
        self.assertIn("WHERE id=%s AND user_id=%s AND chat_id=%s", render)
        self.assertIn('"Audio:" not in (brand_probe.stderr or "")', render)
        self.assertIn('payload.get("brand_motion_media_id", 0)', worker)

    def test_rejects_non_landscape_or_non_sixteen_nine_dimensions(self):
        for width, height in ((360, 640), (640, 480), (0, 0), (-1, 360)):
            with self.subTest(width=width, height=height):
                with self.assertRaises(ValueError):
                    validate_logo_motion_metadata(8.04, width, height)


if __name__ == "__main__":
    unittest.main()
