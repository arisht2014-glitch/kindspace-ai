"""Tests for the minimal optional checkbox context across Aurelora's AI features."""

import json
import unittest

from modules.feature_context import (
    FEATURE_CHECKBOX_OPTIONS,
    build_checkbox_context_block,
)


class FeatureCheckboxContextTests(unittest.TestCase):
    def test_only_features_that_benefit_from_extra_context_have_checkboxes(self):
        expected = {
            "Cyberbullying Detector",
            "Emotional Awareness AI",
            "Rewrite it kindly",
            "Help me reply safely",
        }
        self.assertEqual(set(FEATURE_CHECKBOX_OPTIONS), expected)

    def test_open_ended_and_self_describing_features_have_no_extra_questions(self):
        excluded = {
            "Ask Aurelora anything",
            "Check a message (Tone & Safety)",
            "Video Creator",
            "Interactive Story",
            "Check a screenshot or meme (Image AI)",
            "Digital Citizenship Quiz",
        }
        for feature in excluded:
            with self.subTest(feature=feature):
                self.assertNotIn(feature, FEATURE_CHECKBOX_OPTIONS)

    def test_each_group_is_short_and_has_valid_options(self):
        expected_group_counts = {
            "Cyberbullying Detector": 3,
            "Emotional Awareness AI": 2,
            "Rewrite it kindly": 2,
            "Help me reply safely": 2,
        }
        for feature, groups in FEATURE_CHECKBOX_OPTIONS.items():
            with self.subTest(feature=feature):
                self.assertEqual(len(groups), expected_group_counts[feature])
                self.assertLessEqual(len(groups), 3)
                for group, options in groups:
                    self.assertTrue(group.strip())
                    self.assertTrue(options)
                    self.assertLessEqual(len(options), 8)
                    self.assertTrue(all(option.strip() for option in options))

    def test_cyberbullying_context_focuses_on_frequency_impact_and_pattern(self):
        labels = [label for label, _ in FEATURE_CHECKBOX_OPTIONS["Cyberbullying Detector"]]
        self.assertEqual(
            labels,
            [
                "How often has this happened?",
                "How did it affect the recipient?",
                "Has there been a repeated pattern?",
            ],
        )
        flattened = " ".join(
            option
            for _, options in FEATURE_CHECKBOX_OPTIONS["Cyberbullying Detector"]
            for option in options
        ).lower()
        self.assertNotIn("it seemed meant to hurt", flattened)
        self.assertNotIn("i cannot tell the intention", flattened)

    def test_rewrite_preferences_remove_redundant_writing_instructions(self):
        groups = FEATURE_CHECKBOX_OPTIONS["Rewrite it kindly"]
        labels = [label for label, _ in groups]
        self.assertEqual(labels, ["Who is the message for?", "What tone would you prefer?"])
        flattened = " ".join(option for _, options in groups for option in options).lower()
        self.assertNotIn("keep it close to the original length", flattened)
        self.assertNotIn("avoid adding an apology", flattened)

    def test_selected_checkboxes_are_included_as_context(self):
        selected = {
            "What tone would you prefer?": ["Warm and friendly", "Firm but kind"],
            "Who is the message for?": ["A friend or classmate"],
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
