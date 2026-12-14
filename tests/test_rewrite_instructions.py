"""Regression tests for the Aurelora Rewrite with Kindness prompt."""
import unittest

from modules.rewrite import REWRITE_WITH_KINDNESS_INSTRUCTIONS


class RewriteInstructionTests(unittest.TestCase):
    def test_rewrite_is_not_a_reply(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS.lower()
        self.assertIn("not to reply to it", prompt)
        self.assertIn("do not answer the message", prompt)
        self.assertIn("speak as the recipient", prompt)

    def test_preserves_meaning_and_communicative_purpose(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS.lower()
        self.assertIn("same speaker, recipient, point of view", prompt)
        self.assertIn("a boundary remains a boundary", prompt)
        self.assertIn("a refusal remains a refusal", prompt)
        self.assertIn("do not add reasons, facts, feelings", prompt)

    def test_reference_case_preserves_the_stop_request(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS
        self.assertIn("Input: SHUT UP!!!!!!!!!!!!\nKinder rewrite: Please stop talking.", prompt)
        self.assertIn(
            "Do NOT change this into a reply such as: "
            "Could you please give me a turn to share my thoughts, too?",
            prompt,
        )

    def test_output_is_one_copyable_rewrite(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS.lower()
        self.assertIn("return only valid json", prompt)
        self.assertIn("exactly two string fields", prompt)
        self.assertIn("do not provide several options", prompt)
        self.assertIn("only the rewritten message", prompt)

    def test_natural_student_friendly_tone_is_required(self):
        prompt = REWRITE_WITH_KINDNESS_INSTRUCTIONS.lower()
        self.assertIn("natural, everyday language", prompt)
        self.assertIn("not robotic", prompt)
        self.assertIn("a real student might say", prompt)


if __name__ == "__main__":
    unittest.main()
