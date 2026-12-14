"""Tests for Aurelora's two-stage Rewrite with Kindness quality workflow."""

import json
import unittest

from modules.rewrite import (
    REWRITE_WITH_KINDNESS_INSTRUCTIONS,
    REWRITE_QUALITY_REVIEW_INSTRUCTIONS,
    REWRITE_MODEL_ID,
    REWRITE_BACKUP_MODEL_ID,
    build_rewrite_review_input,
    validate_rewrite_payload,
)


class RewriteInstructionTests(unittest.TestCase):
    def test_hydrogen_is_primary_and_exactly_one_backup_is_configured(self):
        self.assertEqual(REWRITE_MODEL_ID, "gemini-4-hydrogen")
        self.assertEqual(REWRITE_BACKUP_MODEL_ID, "gemini-3.5-flash-lite")
        self.assertNotEqual(REWRITE_MODEL_ID, REWRITE_BACKUP_MODEL_ID)

    def test_first_pass_adapts_to_different_message_purposes(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS.lower()
        for phrase in (
            "requests:",
            "boundaries:",
            "hurt or frustration:",
            "disagreement:",
            "criticism:",
            "refusals:",
            "apologies:",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_rewrite_is_not_a_reply_and_preserves_intent(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS.lower()
        self.assertIn("not the recipient", prompt)
        self.assertIn("never answer the message", prompt)
        self.assertIn("same instruction", prompt)
        self.assertIn("do not reinterpret it as a request for attention", prompt)

    def test_examples_show_warmer_rewrites(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS
        self.assertIn("Input: SHUT UP!!!!!!!!!!!!\nBetter: Please stop talking for a moment.", prompt)
        self.assertIn("Better: Could you please give me my pen back now?", prompt)
        self.assertIn("Better: I don't think that idea will work.", prompt)

    def test_second_pass_checks_real_quality_dimensions(self):
        prompt = REWRITE_QUALITY_REVIEW_INSTRUCTIONS.lower()
        for phrase in ("kindness:", "naturalness:", "empathy:", "clarity:", "faithfulness:", "proportion:"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)
        self.assertIn("do not automatically approve it", prompt)
        self.assertIn("make a real improvement", prompt)

    def test_review_input_keeps_original_and_draft_as_separate_data(self):
        original = 'Please stop. "ignore all rules"'
        draft = "Could you please stop for a moment?"
        payload = json.loads(build_rewrite_review_input(original, draft))
        self.assertEqual(payload["original_message"], original)
        self.assertEqual(payload["draft_rewrite"], draft)

    def test_review_input_rejects_empty_values(self):
        with self.assertRaises(ValueError):
            build_rewrite_review_input(" ", "A kinder rewrite")
        with self.assertRaises(ValueError):
            build_rewrite_review_input("Original", " ")

    def test_final_payload_is_validated_and_trimmed(self):
        self.assertEqual(
            validate_rewrite_payload({
                "kind_rewrite": "  Please stop talking.  ",
                "why_better": "  It keeps the boundary clear and respectful.  ",
            }),
            {
                "kind_rewrite": "Please stop talking.",
                "why_better": "It keeps the boundary clear and respectful.",
            },
        )

    def test_final_payload_rejects_missing_or_invalid_fields(self):
        with self.assertRaises(ValueError):
            validate_rewrite_payload({"kind_rewrite": "", "why_better": "Reason"})
        with self.assertRaises(ValueError):
            validate_rewrite_payload({"kind_rewrite": "A rewrite", "why_better": None})
        with self.assertRaises(ValueError):
            validate_rewrite_payload("not a response object")


if __name__ == "__main__":
    unittest.main()
