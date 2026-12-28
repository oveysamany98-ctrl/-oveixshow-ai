import tempfile
import unittest
from pathlib import Path

from subtitle_burnin import (
    build_persian_subtitle_filter,
    find_persian_font_dir,
    subtitle_font_size,
)


class PersianSubtitleBurninTests(unittest.TestCase):
    def test_style_uses_arabic_font_rtl_centering_and_mobile_safe_outline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fonts = root / "fonts"
            fonts.mkdir()
            (fonts / "NotoSansArabic-Regular.ttf").write_bytes(b"font-fixture")
            subtitle = root / "captions.srt"
            subtitle.write_text(
                "1\\n00:00:00,000 --> 00:00:01,200\\nسلام، من پریسا هستم.\\n",
                encoding="utf-8",
            )
            filter_value = build_persian_subtitle_filter(subtitle, fonts, 1080, 1920)
            self.assertIn("FontName=Noto Sans Arabic", filter_value)
            self.assertIn("Alignment=2", filter_value)
            self.assertIn("Outline=2.2", filter_value)
            self.assertIn("MarginV=106", filter_value)
            self.assertIn("FontSize=39", filter_value)

    def test_font_size_scales_for_landscape_and_portrait(self):
        self.assertEqual(subtitle_font_size(1280, 720), 26)
        self.assertEqual(subtitle_font_size(1080, 1920), 39)

    def test_missing_font_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(FileNotFoundError, "Noto Sans Arabic"):
                find_persian_font_dir([Path(tmp)])

    def test_empty_srt_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fonts = root / "fonts"
            fonts.mkdir()
            (fonts / "NotoSansArabic-Regular.ttf").write_bytes(b"font-fixture")
            subtitle = root / "captions.srt"
            subtitle.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(FileNotFoundError, "missing or empty"):
                build_persian_subtitle_filter(subtitle, fonts, 640, 360)


if __name__ == "__main__":
    unittest.main()
