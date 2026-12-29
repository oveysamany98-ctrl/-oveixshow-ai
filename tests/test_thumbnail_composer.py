import io
import unittest
from pathlib import Path

from PIL import Image

from thumbnail_composer import (
    FONT_CANDIDATES,
    ThumbnailCompositionError,
    compose_persian_thumbnail,
)


HAS_FONT = any(Path(path).is_file() for path in FONT_CANDIDATES)


@unittest.skipUnless(HAS_FONT, "No system Persian-capable font is installed in this test environment.")
class PersianThumbnailCompositionTests(unittest.TestCase):
    @staticmethod
    def background(width, height):
        output = io.BytesIO()
        Image.new("RGB", (width, height), (70, 95, 125)).save(output, format="PNG")
        return output.getvalue()

    def test_composes_persian_title_on_landscape_thumbnail(self):
        raw, width, height = compose_persian_thumbnail(
            self.background(1280, 720),
            "این یک عنوان فارسی جذاب برای ویدیوی اویکس شو است",
            "long_video",
        )
        result = Image.open(io.BytesIO(raw))
        self.assertEqual(result.size, (1280, 720))
        self.assertEqual(result.format, "PNG")
        self.assertGreater(len(raw), 1000)

    def test_composes_persian_title_on_portrait_thumbnail(self):
        raw, width, height = compose_persian_thumbnail(
            self.background(720, 1280),
            "این عنوان مخصوص شورت است",
            "short",
        )
        self.assertEqual((width, height), (720, 1280))
        self.assertEqual(Image.open(io.BytesIO(raw)).size, (720, 1280))

    def test_rejects_empty_or_overlong_title(self):
        with self.assertRaises(ThumbnailCompositionError):
            compose_persian_thumbnail(self.background(1280, 720), "", "long_video")
        with self.assertRaises(ThumbnailCompositionError):
            compose_persian_thumbnail(self.background(1280, 720), "ع" * 181, "long_video")

    def test_rejects_wrong_background_aspect_ratio(self):
        with self.assertRaises(ThumbnailCompositionError):
            compose_persian_thumbnail(self.background(1280, 720), "عنوان فارسی", "short")


if __name__ == "__main__":
    unittest.main()
