"""Unit tests for Canva's page-level export coverage checks."""
import importlib.util
import pathlib
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "modules" / "canva_integration.py"

# Import only the pure coverage helper; no Canva or Streamlit session is needed.
fake_streamlit = types.ModuleType("streamlit")
fake_streamlit.secrets = {}
fake_streamlit.session_state = {}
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

spec = importlib.util.spec_from_file_location("aurelora_canva_integration", MODULE_PATH)
canva = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canva)


class CanvaPageCoverageTests(unittest.TestCase):
    def test_omitted_page_numbers_means_all_pages(self):
        self.assertTrue(canva._format_supports_all_pages({}, 4))

    def test_complete_page_list_is_accepted(self):
        self.assertTrue(
            canva._format_supports_all_pages({"page_numbers": [1, 2, 3, 4]}, 4)
        )

    def test_partial_page_list_is_rejected(self):
        self.assertFalse(
            canva._format_supports_all_pages({"page_numbers": [1, 2, 4]}, 4)
        )

    def test_empty_page_list_is_rejected(self):
        self.assertFalse(canva._format_supports_all_pages({"page_numbers": []}, 2))

    def test_missing_format_is_rejected(self):
        self.assertFalse(canva._format_supports_all_pages(None, 2))

    def test_invalid_page_numbers_are_rejected(self):
        self.assertFalse(
            canva._format_supports_all_pages({"page_numbers": ["one", 2]}, 2)
        )


if __name__ == "__main__":
    unittest.main()
