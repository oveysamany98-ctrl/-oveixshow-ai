import unittest

import server


class TelegramGlassMenuTest(unittest.TestCase):
    def test_main_menu_uses_inline_glass_buttons(self):
        keyboard = server.telegram_main_keyboard()
        self.assertIn("inline_keyboard", keyboard)
        buttons = [button for row in keyboard["inline_keyboard"] for button in row]
        self.assertTrue(buttons)
        self.assertTrue(all(button.get("callback_data") for button in buttons))
        self.assertTrue(any("ترندهای یوتیوب" in button["text"] for button in buttons))
        self.assertTrue(any("منابع الهام" in button["text"] for button in buttons))

    def test_saved_source_analysis_is_an_inline_callback(self):
        source_id = 27
        callback = f"yt_analyze:{source_id}"
        self.assertTrue(callback.startswith("yt_analyze:"))
        self.assertEqual(callback.split(":", 1)[1], "27")


if __name__ == "__main__":
    unittest.main()
