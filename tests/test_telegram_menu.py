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
                "menu_status", "menu_upload", "menu_report", "clip_start", "menu_shorts", "yt_categories",
                "yt_trends", "yt_search", "yt_sources", "menu_help",
            ],
        )
        self.assertTrue(all(any(0x0600 <= ord(ch) <= 0x06FF for ch in b["text"]) for b in buttons))


    def test_saved_script_keyboard_exposes_phone_first_review_actions(self):
        keyboard = server.saved_script_keyboard([{"id": 42}])["inline_keyboard"]
        callbacks = [button["callback_data"] for row in keyboard for button in row]
        self.assertEqual(callbacks, [
            "script_seo:42",
            "script_seo_refresh:42",
            "script_shortseo:42",
            "script_full:42",
            "script_storyboard:42",
            "script_visuals:42",
            "menu_home",
        ])
        labels = [button["text"] for row in keyboard for button in row]
        self.assertTrue(any("استوری‌بورد" in label for label in labels))
        self.assertTrue(any("پرامپت‌های تصویری" in label for label in labels))



if __name__ == "__main__":
    unittest.main()
