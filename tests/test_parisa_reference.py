import unittest

from parisa_reference import detect_reference_image_format


class ParisaReferenceTests(unittest.TestCase):
    def test_detects_jpeg(self):
        self.assertEqual(detect_reference_image_format(b"\xff\xd8\xffpayload", "parisa.jpg"), "jpeg")

    def test_detects_png(self):
        self.assertEqual(detect_reference_image_format(b"\x89PNG\r\n\x1a\npayload", "parisa.png"), "png")

    def test_detects_webp(self):
        self.assertEqual(detect_reference_image_format(b"RIFFxxxxWEBPpayload", "parisa.webp"), "webp")

    def test_rejects_mime_or_extension_spoofing(self):
        with self.assertRaises(ValueError):
            detect_reference_image_format(b"not an image", "parisa.jpg")
        with self.assertRaises(ValueError):
            detect_reference_image_format(b"\xff\xd8\xffpayload", "parisa.png")

    def test_rejects_empty_oversized_and_unsupported_extension(self):
        with self.assertRaises(ValueError):
            detect_reference_image_format(b"", "parisa.jpg")
        with self.assertRaises(ValueError):
            detect_reference_image_format(b"x" * (15 * 1024 * 1024 + 1), "parisa.jpg")
        with self.assertRaises(ValueError):
            detect_reference_image_format(b"\xff\xd8\xffpayload", "parisa.gif")


if __name__ == "__main__":
    unittest.main()
