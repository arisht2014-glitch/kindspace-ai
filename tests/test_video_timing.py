"""Unit tests for exact Video Creator runtime and narration budgeting."""
import ast
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "modules" / "video_maker.py"
SOURCE = SOURCE_PATH.read_text(encoding="utf-8")

PURE_HELPERS = {
    "_target_video_duration",
    "_narration_word_budget",
    "_distribute_word_budget",
    "_limit_narration_words",
    "_audio_tempo_filter",
    "_compact_cue_label",
}

tree = ast.parse(SOURCE)
functions = [
    node for node in tree.body
    if isinstance(node, ast.FunctionDef) and node.name in PURE_HELPERS
]
if {node.name for node in functions} != PURE_HELPERS:
    raise AssertionError("A Video Creator timing helper is missing.")

namespace = {
    "ALLOWED_DURATIONS": tuple(range(30, 61)),
    "re": re,
}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(SOURCE_PATH), "exec"), namespace)

target_duration = namespace["_target_video_duration"]
narration_word_budget = namespace["_narration_word_budget"]
distribute_word_budget = namespace["_distribute_word_budget"]
limit_narration_words = namespace["_limit_narration_words"]
audio_tempo_filter = namespace["_audio_tempo_filter"]
compact_cue_label = namespace["_compact_cue_label"]


class VideoTimingTests(unittest.TestCase):
    def test_selected_slider_seconds_are_used_as_the_exact_target(self):
        self.assertEqual(target_duration(30), 30.0)
        self.assertEqual(target_duration(45), 45.0)
        self.assertEqual(target_duration(60), 60.0)

    def test_duration_target_is_clamped_to_supported_slider_range(self):
        self.assertEqual(target_duration(10), 30.0)
        self.assertEqual(target_duration(90), 60.0)

    def test_narration_word_budget_scales_with_selected_duration(self):
        self.assertEqual(narration_word_budget(30, 4), 54)
        self.assertEqual(narration_word_budget(60, 6), 108)

    def test_scene_word_budgets_sum_to_exact_total(self):
        budgets = distribute_word_budget(54, 4)
        self.assertEqual(sum(budgets), 54)
        self.assertEqual(len(budgets), 4)
        self.assertTrue(all(item > 0 for item in budgets))

    def test_narration_is_limited_without_exceeding_scene_budget(self):
        text = (
            "First sentence has six words here. "
            "Second sentence also has six words here. "
            "Third sentence adds several more words to the narration."
        )
        result = limit_narration_words(text, 7)
        self.assertLessEqual(len(result.split()), 7)
        self.assertTrue(result.endswith("."))

    def test_long_audio_is_sped_up_without_changing_pitch_then_padded(self):
        self.assertEqual(audio_tempo_filter(40, 30), "atempo=1.33333,apad")
        self.assertEqual(audio_tempo_filter(125, 30), "atempo=2.0,atempo=2.0,atempo=1.04167,apad")

    def test_short_audio_is_padded_without_slowing_speech(self):
        self.assertEqual(audio_tempo_filter(25, 30), "apad")
        self.assertEqual(audio_tempo_filter(10, 30), "apad")

    def test_rendering_no_longer_extends_duration_to_fit_narration(self):
        self.assertNotIn("actual_duration", SOURCE)
        self.assertIn("target_duration = _target_video_duration(duration)", SOURCE)
        self.assertIn('"-t", str(target_duration)', SOURCE)

    def test_final_canva_and_fallback_outputs_are_duration_checked(self):
        self.assertGreaterEqual(
            SOURCE.count("_probe_media_duration(ffmpeg, output)"),
            2,
        )
        self.assertIn("abs(rendered_duration - target_duration) > 0.20", SOURCE)

    def test_script_prompt_is_duration_aware(self):
        self.assertIn("The complete voice-over must fit a hard runtime of exactly", SOURCE)
        self.assertIn("Use no more than {narration_word_budget} spoken words", SOURCE)

    def test_cue_labels_keep_complete_words_instead_of_midword_clipping(self):
        self.assertEqual(compact_cue_label("Causes serious emotional harm", "IDEA 1"), "Causes serious")
        self.assertEqual(compact_cue_label("Differs from factual information", "IDEA 2"), "Differs from")
        self.assertEqual(compact_cue_label("Involves repeated behaviour", "IDEA 3"), "Involves repeated")

    def test_empty_cue_labels_use_the_numbered_fallback(self):
        self.assertEqual(compact_cue_label("!!!", "IDEA 3"), "IDEA 3")


if __name__ == "__main__":
    unittest.main()
