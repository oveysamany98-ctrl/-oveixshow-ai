import unittest

from parisa_script_extractor import (
    ParisaScriptExtractionError,
    extract_spoken_persian_script,
    split_spoken_persian_script,
)


class ParisaScriptExtractorTests(unittest.TestCase):
    def test_extracts_spoken_section_without_storyboard_or_visual_briefs(self):
        package = """4. Full Persian spoken script for a 10–15 minute video.
[[PARISA_INTRO_BEGIN]]
سلام بچه‌ها، خوش اومدین به اویکس‌شو. من پریسا هستم.
[[PARISA_INTRO_END]]
[[PARISA_MAIN_BEGIN]]
امروز می‌خواهیم یک موضوع جالب را با هم بررسی کنیم. این بخش متن اصلی گفتار است.
5. COMPLETE scene-by-scene storyboard covering the entire runtime.
[STORYBOARD_BEGIN]
این متن نباید وارد نریشن شود.
[VISUAL_BRIEFS_BEGIN]
This English visual prompt must never be narrated.
"""
        spoken = extract_spoken_persian_script(package)
        intro, main = split_spoken_persian_script(spoken)
        self.assertIn("پَریسا هَستَم", intro)
        self.assertIn("متن اصلی گفتار", main)
        self.assertNotIn("storyboard", spoken.lower())
        self.assertNotIn("visual prompt", spoken.lower())

    def test_automatic_diacritics_are_applied_during_script_extraction(self):
        package = """4. Full Persian spoken script for a video.
[[PARISA_INTRO_BEGIN]]
سلام بچه‌ها، من پریسا هستم و خوش اومدین به اویکس‌شو. امروز قراره با هم یه موضوع جالب رو بررسی کنیم.
[[PARISA_INTRO_END]]
[[PARISA_MAIN_BEGIN]]
این متن اصلی گفتاری است که باید برای تولید صدا آماده شود و شامل جمله‌های کافی برای تست است.
5. COMPLETE scene-by-scene storyboard covering the entire runtime.
"""
        spoken = extract_spoken_persian_script(package)
        self.assertIn("سَلام", spoken)
        self.assertIn("بَچّه‌ها", spoken)
        self.assertIn("پَریسا", spoken)
        self.assertIn("قَراره", spoken)
    def test_legacy_script_uses_first_paragraph_as_intro(self):
        intro, main = split_spoken_persian_script(
            "سلام بچه‌ها، من پریسا هستم و خوش آمدید.\n\n"
            "امروز موضوع اصلی را بررسی می‌کنیم و جزئیات را توضیح می‌دهیم."
        )
        self.assertIn("پریسا", intro)
        self.assertIn("موضوع اصلی", main)

    def test_incomplete_markers_fail_closed(self):
        with self.assertRaises(ParisaScriptExtractionError):
            split_spoken_persian_script(
                "[[PARISA_INTRO_BEGIN]]سلام من پریسا هستم. [[PARISA_MAIN_BEGIN]]متن اصلی طولانی است."
            )

    def test_missing_storyboard_boundary_fails_closed(self):
        with self.assertRaises(ParisaScriptExtractionError):
            extract_spoken_persian_script(
                "4. Full Persian spoken script for a video.\n"
                "سلام، این متن گفتاری به اندازه کافی طولانی است اما مرز بعدی ندارد."
            )


if __name__ == "__main__":
    unittest.main()
