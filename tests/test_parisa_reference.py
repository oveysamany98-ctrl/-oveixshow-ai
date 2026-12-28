import unittest
from pathlib import Path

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

    def test_telegram_reference_registration_is_owner_scoped_and_explicit(self):
        server = (Path(__file__).resolve().parents[1] / "server.py").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS parisa_identity_assets", server)
        self.assertIn("def register_parisa_identity_reference", server)
        self.assertIn('if command_name.startswith("parisa_reference_set:"):', server)
        self.assertIn('callback_data": f"parisa_reference_set:{row[\'id\']}"', server)
        self.assertIn("image/jpeg,image/png,image/webp", server)
        self.assertIn("owner_mismatch", server)
        self.assertIn("identity_model_connected", server)
        self.assertIn("CREATE TABLE IF NOT EXISTS parisa_identity_model_assets", server)
        self.assertIn("def register_parisa_identity_model", server)
        self.assertIn("parisa_model_set:yunet", server)
        self.assertIn("parisa_model_set:sface", server)
        self.assertIn("parisa_models_not_registered", server)
        self.assertIn("parisa_model_checksum_mismatch", server)
        self.assertIn("CREATE TABLE IF NOT EXISTS parisa_room_assets", server)
        self.assertIn("def register_parisa_room_reference", server)
        self.assertIn('callback_data": f"parisa_room_set:{row[\'id\']}"', server)
        self.assertIn('callback_data": f"parisa_room_set:{row[\\'id\\']}"', server)
        self.assertIn("owner-mismatch", server.lower())
        self.assertIn("owner-approved Parisa ROOM reference image", server)
        self.assertIn("ROOM-UNVERIFIED", server)



if __name__ == "__main__":
    unittest.main()
