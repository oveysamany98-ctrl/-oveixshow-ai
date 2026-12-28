import unittest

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

    def test_rejects_non_landscape_or_non_sixteen_nine_dimensions(self):
        for width, height in ((360, 640), (640, 480), (0, 0), (-1, 360)):
            with self.subTest(width=width, height=height):
                with self.assertRaises(ValueError):
                    validate_logo_motion_metadata(8.04, width, height)


if __name__ == "__main__":
    unittest.main()
