import unittest

import server


class TelegramOwnerAccessTest(unittest.TestCase):
    def setUp(self):
        self.owner = {"user_id": 12345, "chat_id": 12345}

    def test_allows_owner_in_the_claimed_private_chat(self):
        self.assertTrue(
            server.telegram_owner_chat_allowed("private", 12345, 12345, self.owner)
        )

    def test_rejects_group_chat_even_when_owner_is_sender(self):
        self.assertFalse(
            server.telegram_owner_chat_allowed("group", 12345, -100123, self.owner)
        )

    def test_rejects_same_user_from_a_different_private_chat(self):
        self.assertFalse(
            server.telegram_owner_chat_allowed("private", 12345, 67890, self.owner)
        )

    def test_rejects_a_different_user(self):
        self.assertFalse(
            server.telegram_owner_chat_allowed("private", 67890, 67890, self.owner)
        )

    def test_rejects_missing_owner(self):
        self.assertFalse(
            server.telegram_owner_chat_allowed("private", 12345, 12345, None)
        )


if __name__ == "__main__":
    unittest.main()
