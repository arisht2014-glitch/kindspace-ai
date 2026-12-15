"""Tests for Aurelora's feature-specific optional context and quality choices."""

import json
import unittest

from modules.feature_context import (
    FEATURE_CHECKBOX_OPTIONS,
    build_checkbox_context_block,
)


class FeatureCheckboxContextTests(unittest.TestCase):
    def test_context_is_available_for_features_that_benefit_from_it(self):
        expected = {
            "Ask Aurelora anything",
            "Cyberbullying Detector",
            "Emotional Awareness AI",
            "Check a message (Tone & Safety)",
            "Rewrite it kindly",
            "Help me reply safely",
            "Check a screenshot or meme (Image AI)",
        }
        self.assertEqual(set(FEATURE_CHECKBOX_OPTIONS), expected)

    def test_video_story_and_quiz_keep_their_dedicated_controls(self):
        excluded = {"Video Creator", "Interactive Story", "Digital Citizenship Quiz"}
        for feature in excluded:
            with self.subTest(feature=feature):
                self.assertNotIn(feature, FEATURE_CHECKBOX_OPTIONS)

    def test_each_feature_has_useful_non_empty_checkbox_groups(self):
        expected_group_counts = {
            "Ask Aurelora anything": 2,
            "Cyberbullying Detector": 5,
            "Emotional Awareness AI": 4,
            "Check a message (Tone & Safety)": 2,
            "Rewrite it kindly": 4,
            "Help me reply safely": 4,
            "Check a screenshot or meme (Image AI)": 2,
        }
        for feature, groups in FEATURE_CHECKBOX_OPTIONS.items():
            with self.subTest(feature=feature):
                self.assertEqual(len(groups), expected_group_counts[feature])
                for label, options in groups:
                    self.assertTrue(label.strip())
                    self.assertTrue(options)
                    self.assertLessEqual(len(options), 8)
                    self.assertTrue(all(option.strip() for option in options))

    def test_cyberbullying_has_behaviour_frequency_impact_and_boundary_context(self):
        labels = [label for label, _ in FEATURE_CHECKBOX_OPTIONS["Cyberbullying Detector"]]
        self.assertEqual(len(labels), 5)
        self.assertTrue(any("behaviour" in label.lower() for label in labels))
        self.assertTrue(any("often" in label.lower() for label in labels))
        self.assertTrue(any("affected" in label.lower() for label in labels))
        self.assertTrue(any("boundary" in label.lower() for label in labels))

    def test_rewrite_checkboxes_capture_intent_audience_tone_and_constraints(self):
        labels = [label for label, _ in FEATURE_CHECKBOX_OPTIONS["Rewrite it kindly"]]
        self.assertEqual(
            labels,
            [
                "Who is the message for?",
                "What is the message trying to do?",
                "What tone would you prefer?",
                "What matters most in the rewrite?",
            ],
        )

    def test_selected_checkboxes_are_included_as_context(self):
        selected = {
            "What tone would you prefer?": ["Warm and friendly", "Firm but kind"],
            "Who is the message for?": ["A friend or classmate"],
        }
        prompt_block = build_checkbox_context_block(selected)
        self.assertIn("OPTIONAL CHECKBOX CONTEXT SELECTED BY THE STUDENT", prompt_block)
        self.assertIn("not independently verified facts", prompt_block)
        encoded = prompt_block.split("\n", 1)[1].split("\nThese are", 1)[0]
        self.assertEqual(json.loads(encoded), selected)

    def test_empty_selection_does_not_add_prompt_context(self):
        self.assertEqual(build_checkbox_context_block({}), "")
        self.assertEqual(build_checkbox_context_block(None), "")


if __name__ == "__main__":
    unittest.main()
