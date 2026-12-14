"""Tests for the Interactive Story word-count and paragraph controls."""
import ast
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_SOURCE = ROOT / "app.py"


def load_story_helpers():
    tree = ast.parse(APP_SOURCE.read_text(encoding="utf-8"))
    wanted = {"_story_section_targets", "_normalise_story_paragraphs"}
    nodes = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    if {node.name for node in nodes} != wanted:
        raise AssertionError("Interactive Story helper functions were not found.")
    namespace = {"re": re}
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(module, str(APP_SOURCE), "exec"), namespace)
    return namespace


HELPERS = load_story_helpers()
story_section_targets = HELPERS["_story_section_targets"]
normalise_story_paragraphs = HELPERS["_normalise_story_paragraphs"]


class StoryControlsTests(unittest.TestCase):
    def test_word_and_paragraph_targets_are_split_across_both_story_parts(self):
        targets = story_section_targets(500, 6)
        self.assertEqual(targets["total_words"], 500)
        self.assertEqual(targets["total_paragraphs"], 6)
        self.assertEqual(targets["opening_words"] + targets["ending_words"], 500)
        self.assertEqual(targets["opening_paragraphs"] + targets["ending_paragraphs"], 6)
        self.assertEqual(targets["opening_paragraphs"], 3)
        self.assertEqual(targets["ending_paragraphs"], 3)

    def test_story_targets_are_clamped_to_slider_ranges(self):
        low = story_section_targets(1, 0)
        high = story_section_targets(5000, 50)
        self.assertEqual(low["total_words"], 50)
        self.assertEqual(low["total_paragraphs"], 2)
        self.assertEqual(high["total_words"], 2500)
        self.assertEqual(high["total_paragraphs"], 15)

    def test_excess_paragraphs_are_combined_without_losing_text(self):
        source = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph.\n\nFourth paragraph."
        result = normalise_story_paragraphs(source, 2)
        paragraphs = result.split("\n\n")
        self.assertEqual(len(paragraphs), 2)
        for sentence in ("First paragraph.", "Second paragraph.", "Third paragraph.", "Fourth paragraph."):
            self.assertIn(sentence, result)


    def test_requested_maximum_paragraph_count_is_exact(self):
        source = " ".join(
            f"Paragraph {index} has a complete sentence."
            for index in range(1, 31)
        )
        result = normalise_story_paragraphs(source, 15)
        paragraphs = result.split("\n\n")
        self.assertEqual(len(paragraphs), 15)
        self.assertTrue(all(paragraph.strip() for paragraph in paragraphs))

    def test_short_paragraph_count_is_split_at_sentence_boundaries(self):
        source = "First sentence. Second sentence. Third sentence. Fourth sentence."
        result = normalise_story_paragraphs(source, 4)
        paragraphs = result.split("\n\n")
        self.assertEqual(len(paragraphs), 4)
        self.assertEqual(
            [item.strip() for item in paragraphs],
            ["First sentence.", "Second sentence.", "Third sentence.", "Fourth sentence."],
        )

    def test_exact_count_is_enforced_even_when_model_returns_too_few_sentences(self):
        source = "A student found a lost notebook and decided to return it."
        result = normalise_story_paragraphs(source, 5)
        paragraphs = result.split("\n\n")
        self.assertEqual(len(paragraphs), 5)
        self.assertTrue(all(paragraph.strip() for paragraph in paragraphs))
        self.assertEqual(" ".join(result.split()), source)

    def test_complete_story_flow_regenerates_from_the_beginning_after_a_choice(self):
        source = APP_SOURCE.read_text(encoding="utf-8")
        self.assertIn("write the entire story from its opening scene through its final conclusion", source)
        self.assertIn("The story must contain EXACTLY", source)
        self.assertIn("Return ONLY valid JSON with the single key story_text", source)
        self.assertIn('conversation["pending_story"] = None', source)


if __name__ == "__main__":
    unittest.main()
