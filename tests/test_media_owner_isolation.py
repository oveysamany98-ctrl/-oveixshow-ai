import unittest

import server


class MediaOwnerIsolationTest(unittest.TestCase):
    def test_same_owner_and_private_chat_is_allowed(self):
        rows = [
            {"user_id": 10, "chat_id": 10},
            {"user_id": 10, "chat_id": 10},
        ]
        self.assertTrue(server.media_rows_have_same_owner(rows))

    def test_different_user_is_rejected(self):
        rows = [
            {"user_id": 10, "chat_id": 10},
            {"user_id": 11, "chat_id": 11},
        ]
        self.assertFalse(server.media_rows_have_same_owner(rows))

    def test_same_user_different_chat_is_rejected(self):
        rows = [
            {"user_id": 10, "chat_id": 10},
            {"user_id": 10, "chat_id": 99},
        ]
        self.assertFalse(server.media_rows_have_same_owner(rows))

    def test_empty_media_list_is_rejected(self):
        self.assertFalse(server.media_rows_have_same_owner([]))


if __name__ == "__main__":
    unittest.main()
