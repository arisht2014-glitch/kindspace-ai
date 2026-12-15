"""Regression tests for Aurelora's universal response quality prompt."""

import unittest

from kindspace_core import (
    RESPONSE_EXCELLENCE_STANDARD,
    SYSTEM_INSTRUCTION,
    prepare_generation_prompt,
)


class ResponseExcellenceTests(unittest.TestCase):
    def test_plain_prompt_receives_system_identity_and_quality_standard(self):
        prepared = prepare_generation_prompt("Answer this student's question.")
        self.assertTrue(prepared.startswith(SYSTEM_INSTRUCTION))
        self.assertIn(RESPONSE_EXCELLENCE_STANDARD, prepared)
        self.assertIn("meaningful insight", prepared.lower())
        self.assertIn("concrete", prepared.lower())

    def test_existing_system_prompt_is_not_duplicated(self):
        prompt = f"{SYSTEM_INSTRUCTION}\n\nTASK: Explain a difficult friendship situation."
        prepared = prepare_generation_prompt(prompt)
        self.assertEqual(prepared.count(SYSTEM_INSTRUCTION), 1)
        self.assertEqual(prepared.count(RESPONSE_EXCELLENCE_STANDARD), 1)

    def test_strict_output_formats_and_safety_are_preserved(self):
        prepared = prepare_generation_prompt(
            f"{SYSTEM_INSTRUCTION}\n\nReturn ONLY valid JSON with exactly two keys."
        )
        self.assertIn("Never sacrifice a required schema, JSON structure", prepared)
        self.assertIn("Keep all safeguarding and privacy rules", prepared)
        self.assertIn("Return ONLY valid JSON with exactly two keys.", prepared)

    def test_invalid_prompts_are_rejected(self):
        with self.assertRaises(ValueError):
            prepare_generation_prompt("")
        with self.assertRaises(ValueError):
            prepare_generation_prompt("   ")


if __name__ == "__main__":
    unittest.main()
