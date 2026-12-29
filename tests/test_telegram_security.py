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

    def test_webhook_authenticates_secret_before_reading_update(self):
        import inspect
        source = inspect.getsource(server.telegram_webhook)
        self.assertIn('x-telegram-bot-api-secret-token', source)
        self.assertIn('hmac.compare_digest', source)
        self.assertLess(source.index('hmac.compare_digest'), source.index('update = await request.json()'))

    def test_webhook_checks_owner_before_private_callback_actions(self):
        import inspect
        source = inspect.getsource(server.telegram_webhook_impl)
        self.assertLess(
            source.index('if not telegram_owner_chat_allowed'),
            source.index('if command_name.startswith("media_download:")'),
        )

    def test_upload_links_use_hashed_random_single_use_tokens(self):
        import inspect
        issue_source = inspect.getsource(server.issue_media_upload_link)
        presign_source = inspect.getsource(server.media_presign)
        complete_source = inspect.getsource(server.media_complete)
        self.assertIn('secrets.token_urlsafe(32)', issue_source)
        self.assertIn('hashlib.sha256(raw_token.encode()).hexdigest()', issue_source)
        self.assertIn('NOW() + INTERVAL \'30 minutes\'', issue_source)
        self.assertIn('used_at IS NULL AND expires_at > NOW()', presign_source)
        self.assertIn('owner["object_key"] != key', complete_source)
        self.assertIn('SET used_at=NOW()', complete_source)

    def test_rejects_missing_owner(self):
        self.assertFalse(
            server.telegram_owner_chat_allowed("private", 12345, 12345, None)
        )

    def test_owner_bootstrap_requires_explicit_matching_identity(self):
        self.assertTrue(
            server.telegram_owner_bootstrap_allowed(12345, 12345, "12345", "12345")
        )
        self.assertFalse(
            server.telegram_owner_bootstrap_allowed(12345, 12345, None, None)
        )
        self.assertFalse(
            server.telegram_owner_bootstrap_allowed(12345, 12345, "67890", "12345")
        )
        self.assertFalse(
            server.telegram_owner_bootstrap_allowed(12345, 12345, "12345", "67890")
        )
        self.assertFalse(
            server.telegram_owner_bootstrap_allowed(12345, 12345, "not-an-id", "12345")
        )

    def test_webhook_bootstrap_uses_preconfigured_owner_ids(self):
        import inspect
        source = inspect.getsource(server.telegram_webhook_impl)
        self.assertIn('TELEGRAM_OWNER_USER_ID', source)
        self.assertIn('TELEGRAM_OWNER_CHAT_ID', source)
        self.assertIn('telegram_owner_bootstrap_allowed', source)


if __name__ == "__main__":
    unittest.main()
