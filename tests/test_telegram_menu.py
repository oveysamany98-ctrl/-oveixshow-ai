import unittest

import server


class TelegramMenuTest(unittest.TestCase):
    def test_keyboard_uses_persian_labels_and_callback_data(self):
        keyboard = server.telegram_main_keyboard()["inline_keyboard"]
        buttons = [button for row in keyboard for button in row]
        self.assertEqual(
            [button["callback_data"] for button in buttons],
            [
                "menu_create", "menu_ideas", "menu_auto", "menu_scripts",
                "menu_status", "menu_upload", "clip_start", "menu_shorts", "yt_categories",
                "yt_trends", "yt_search", "yt_sources", "menu_help",
            ],
        )
        self.assertTrue(all(any(0x0600 <= ord(ch) <= 0x06FF for ch in b["text"]) for b in buttons))


if __name__ == "__main__":
    unittest.main()
