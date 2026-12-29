import base64
import struct
import unittest

from thumbnail_assets import extract_png_from_interaction, ThumbnailImageError


def fake_png(width, height):
    return (
        b"\x89PNG\r\n\x1a\n"
        + struct.pack(">I", 13)
        + b"IHDR"
        + struct.pack(">II", width, height)
        + b"\x08\x02\x00\x00\x00"
        + b"\x00\x00\x00\x00"
        + struct.pack(">I", 0)
        + b"IEND"
        + b"\x00\x00\x00\x00"
    )


def response_for(raw, mime="image/png"):
    return {
        "steps": [{
            "type": "model_output",
            "content": [{"type": "image", "mime_type": mime, "data": base64.b64encode(raw).decode("ascii")}],
        }]
    }


class ThumbnailAssetTests(unittest.TestCase):
    def test_extracts_valid_landscape_png(self):
        raw, width, height = extract_png_from_interaction(response_for(fake_png(1344, 756)), "16:9")
        self.assertEqual((width, height), (1344, 756))
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")

    def test_extracts_valid_portrait_png(self):
        _, width, height = extract_png_from_interaction(response_for(fake_png(756, 1344)), "9:16")
        self.assertEqual((width, height), (756, 1344))

    def test_rejects_wrong_aspect_ratio(self):
        with self.assertRaises(ThumbnailImageError):
            extract_png_from_interaction(response_for(fake_png(1344, 756)), "9:16")

    def test_rejects_non_png_mime(self):
        with self.assertRaises(ThumbnailImageError):
            extract_png_from_interaction(response_for(fake_png(1344, 756), "image/jpeg"), "16:9")

    def test_rejects_multiple_images(self):
        result = response_for(fake_png(1344, 756))
        result["steps"][0]["content"].append(result["steps"][0]["content"][0])
        with self.assertRaises(ThumbnailImageError):
            extract_png_from_interaction(result, "16:9")

    def test_rejects_small_resolution(self):
        with self.assertRaises(ThumbnailImageError):
            extract_png_from_interaction(response_for(fake_png(640, 360)), "16:9")

    def test_rejects_invalid_base64(self):
        result = response_for(fake_png(1344, 756))
        result["steps"][0]["content"][0]["data"] = "%%%not-base64%%%"
        with self.assertRaises(ThumbnailImageError):
            extract_png_from_interaction(result, "16:9")

    def test_rejects_missing_image(self):
        with self.assertRaises(ThumbnailImageError):
            extract_png_from_interaction({"steps": []}, "16:9")


if __name__ == "__main__":
    unittest.main()
