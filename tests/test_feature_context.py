"""Tests for optional checkbox context across Aurelora's AI features."""

import json
import unittest

from modules.feature_context import (
    FEATURE_CHECKBOX_OPTIONS,
    build_checkbox_context_block,
)


class FeatureCheckboxContextTests(unittest.TestCase):
    def test_only_requested_features_have_custom_checkbox_options(self):
        expected = {
            "Ask Aurelora anything",
            "Cyberbullying Detector",
            "Emotional Awareness AI",
            "Check a message (Tone & Safety)",
            "Rewrite it kindly",
            "Help me reply safely",
        }
        self.assertEqual(set(FEATURE_CHECKBOX_OPTIONS), expected)

    def test_requested_features_do_not_have_custom_checkbox_options(self):
        excluded = {
            "Video Creator",
            "Interactive Story",
            "Check a screenshot or meme (Image AI)",
            "Digital Citizenship Quiz",
        }
        for feature in excluded:
            with self.subTest(feature=feature):
                self.assertNotIn(feature, FEATURE_CHECKBOX_OPTIONS)
    def test_each_feature_has_non_empty_groups_and_options(self):
        for feature, groups in FEATURE_CHECKBOX_OPTIONS.items():
            with self.subTest(feature=feature):
                self.assertTrue(groups)
                for group, options in groups:
                    self.assertTrue(group.strip())
                    self.assertTrue(options)
                    self.assertTrue(all(option.strip() for option in options))

    def test_selected_checkboxes_are_included_as_context(self):
        selected = {
            "Preferred tone": ["Warm and friendly", "Firm but kind"],
            "Who it is for": ["A friend or classmate"],
        }
        prompt_block = build_checkbox_context_block(selected)
        self.assertIn("OPTIONAL CHECKBOX CONTEXT SELECTED BY THE STUDENT", prompt_block)
        self.assertIn("not independently verified facts", prompt_block)
        encoded = prompt_block.split("\n", 1)[1].split("\nTreat these", 1)[0]
        self.assertEqual(json.loads(encoded), selected)

    def test_empty_selection_does_not_add_prompt_context(self):
        self.assertEqual(build_checkbox_context_block({}), "")
        self.assertEqual(build_checkbox_context_block(None), "")


if __name__ == "__main__":
    unittest.main()
