import unittest

from parisa_identity import cosine_similarity, evaluate_parisa_identity


class ParisaIdentityTests(unittest.TestCase):
    def test_identical_embeddings_have_perfect_similarity(self):
        self.assertAlmostEqual(cosine_similarity([1, 0, 0], [1, 0, 0]), 1.0)

    def test_reference_and_consistent_frames_are_accepted(self):
        result = evaluate_parisa_identity(
            [1, 0, 0],
            [[0.99, 0.01, 0], [0.98, 0.02, 0], [0.97, 0.03, 0]],
            identity_threshold=0.95,
        )
        self.assertTrue(result["accepted"])
        self.assertEqual(result["status"], "accepted")

    def test_changed_face_is_rejected(self):
        result = evaluate_parisa_identity(
            [1, 0, 0],
            [[1, 0, 0], [0, 1, 0], [1, 0, 0]],
            identity_threshold=0.8,
        )
        self.assertFalse(result["accepted"])
        self.assertEqual(result["code"], "identity_mismatch")

    def test_missing_face_samples_fail_closed(self):
        result = evaluate_parisa_identity([1, 0], [None, None, [1, 0]])
        self.assertFalse(result["accepted"])
        self.assertEqual(result["code"], "insufficient_face_coverage")

    def test_missing_reference_never_passes(self):
        result = evaluate_parisa_identity(None, [[1, 0]])
        self.assertFalse(result["accepted"])
        self.assertEqual(result["code"], "reference_not_registered")

    def test_invalid_embeddings_are_rejected(self):
        for left, right in (([], [1]), ([0, 0], [1, 0]), ([1, 0], [1])):
            with self.subTest(left=left, right=right):
                with self.assertRaises(ValueError):
                    cosine_similarity(left, right)

    def test_non_finite_embeddings_are_rejected(self):
        with self.assertRaises(ValueError):
            cosine_similarity([float("nan"), 1], [1, 0])


if __name__ == "__main__":
    unittest.main()
