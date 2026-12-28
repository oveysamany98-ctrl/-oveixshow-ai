import unittest
from background_music import build_ducked_music_filter, validate_music_rights


class BackgroundMusicRightsTests(unittest.TestCase):
    def valid(self, **overrides):
        values = dict(
            license_type="commercial_license",
            evidence_reference="Invoice/license agreement #12345",
            source_url="https://example.com/license",
            monetized_youtube=True, territory="Worldwide",
            rights_confirmed=True,
        )
        values.update(overrides)
        return validate_music_rights(**values)

    def test_default_policy_requires_explicit_confirmation(self):
        with self.assertRaises(ValueError):
            self.valid(rights_confirmed=False)

    def test_rejects_non_monetized_or_missing_evidence(self):
        with self.assertRaises(ValueError):
            self.valid(monetized_youtube=False)
        with self.assertRaises(ValueError):
            self.valid(evidence_reference="")

    def test_rejects_non_https_source_and_expired_license(self):
        with self.assertRaises(ValueError):
            self.valid(source_url="http://example.com/license")
        with self.assertRaises(ValueError):
            self.valid(expires_on="2000-01-01")

    def test_cc_by_requires_exact_attribution(self):
        with self.assertRaises(ValueError):
            self.valid(license_type="cc_by")
        self.assertEqual(
            self.valid(license_type="cc_by", attribution_text="Music by Artist; CC BY 4.0")["license_type"],
            "cc_by",
        )

    def test_approved_rights_are_normalized(self):
        result = self.valid(expires_on="2099-12-31")
        self.assertTrue(result["monetized_youtube"])
        self.assertEqual(result["territory"], "Worldwide")

    def test_music_is_ducked_under_voice_and_brand_audio_is_preserved(self):
        graph = build_ducked_music_filter(3, include_brand_audio=True)
        self.assertIn("sidechaincompress", graph)
        self.assertIn("ratio=10", graph)
        self.assertIn("[brand][voice][ducked]amix=inputs=3", graph)

    def test_music_mix_without_brand_audio(self):
        graph = build_ducked_music_filter(2, include_brand_audio=False)
        self.assertIn("[voice][ducked]amix=inputs=2", graph)
        self.assertIn("alimiter=limit=0.95[mixed]", graph)


if __name__ == "__main__":
    unittest.main()
