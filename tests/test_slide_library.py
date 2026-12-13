import importlib.util
import pathlib
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "modules" / "slide_library.py"

# The tests exercise matching and extraction only; no Streamlit server or
# outbound GitHub request is needed in CI.
fake_streamlit = types.ModuleType("streamlit")
def cache_data(*args, **kwargs):
    if args and callable(args[0]):
        return args[0]
    return lambda function: function
fake_streamlit.cache_data = cache_data
fake_streamlit.expander = lambda *args, **kwargs: None
sys.modules.setdefault("streamlit", fake_streamlit)

fake_requests = types.ModuleType("requests")
fake_requests.get = lambda *args, **kwargs: None
sys.modules.setdefault("requests", fake_requests)

spec = importlib.util.spec_from_file_location("aurelora_slide_library", MODULE_PATH)
slide_library = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slide_library)

TEX_FIXTURE = r"""
\begin{document}
\begin{frame}{Learning objectives}
\begin{itemize}
\item Recognise harmful online behaviour and respond constructively.
\item Build supportive and respectful digital communities.
\end{itemize}
\end{frame}
\begin{frame}{A simple way forward}
\begin{itemize}
\item Pause before sharing a post or replying to a message.
\item Check the source and report content that breaks community rules.
\end{itemize}
\end{frame}
\end{document}
"""

MARKDOWN_FIXTURE = """
# Intro to digital civility
Digital civility helps people create positive online experiences.

## Online communities
Treat people online with respect and build a supportive community.
"""


class SlideLibraryTests(unittest.TestCase):
    def setUp(self):
        slide_library._download_source = lambda url: (
            TEX_FIXTURE if url.endswith(".tex") else MARKDOWN_FIXTURE
        )

    def test_cyber_bullying_matches_civility_and_harassment(self):
        result = slide_library.get_relevant_learning_sources(
            "Create a video about cyber bullying for students"
        )
        ids = {item["id"] for item in result["sources"]}
        self.assertEqual(ids, {"digital_civility", "harassment"})
        self.assertGreaterEqual(len(result["reference_slides"]), 2)
        self.assertIn("Learning objectives", result["context"])

    def test_emotional_awareness_matches_digital_civility(self):
        result = slide_library.get_relevant_learning_sources(
            "Create a short video about emotional awareness and empathy"
        )
        self.assertEqual([item["id"] for item in result["sources"]], ["digital_civility"])
        self.assertTrue(result["reference_slides"])

    def test_fake_news_matches_information_environment(self):
        result = slide_library.get_relevant_learning_sources(
            "Explain fake news and misinformation"
        )
        self.assertEqual([item["id"] for item in result["sources"]], ["information"])

    def test_aurelora_overview_matches_the_relevant_module_decks(self):
        result = slide_library.get_relevant_learning_sources(
            "Introduce Aurelora AI features to students"
        )
        ids = {item["id"] for item in result["sources"]}
        self.assertEqual(ids, {"digital_civility", "harassment", "moderation", "information"})

    def test_broad_learning_topic_still_gets_core_github_references(self):
        result = slide_library.get_relevant_learning_sources(
            "Create an introductory classroom learning video"
        )
        ids = {item["id"] for item in result["sources"]}
        self.assertEqual(ids, {"digital_civility", "moderation"})
        self.assertTrue(result["reference_slides"])

    def test_beamer_extractor_returns_slide_titles_and_points(self):
        slides = slide_library._extract_tex_slides(TEX_FIXTURE)
        self.assertEqual(slides[0]["title"], "Learning objectives")
        self.assertTrue(any("harmful online behaviour" in point for point in slides[0]["points"]))


if __name__ == "__main__":
    unittest.main()
