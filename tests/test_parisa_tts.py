import unittest

from parisa_tts import validate_persian_text


class ParisaTtsInputTests(unittest.TestCase):
    def test_normalizes_whitespace(self):
        self.assertEqual(validate_persian_text("  سلام\\n  پریسا  "), "سلام پریسا")

    def test_rejects_empty_text(self):
        with self.assertRaises(ValueError):
            validate_persian_text("   ")

    def test_rejects_non_persian_text(self):
        with self.assertRaises(ValueError):
            validate_persian_text("Hello there")

    def test_rejects_oversized_text(self):
        with self.assertRaises(ValueError):
            validate_persian_text("ا" * 12001)


if __name__ == "__main__":
    unittest.main()
