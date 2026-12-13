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
    def test_nested_canva_settings_are_found(self):
        nested = {"canva": {
            "CANVA_CLIENT_ID": "client-id",
            "CANVA_CLIENT_SECRET": "client-secret",
            "CANVA_REDIRECT_URI": "https://example.test/",
        }}
        self.assertEqual(canva._find_nested_secret(nested, "CANVA_CLIENT_ID"), "client-id")
        self.assertEqual(canva._find_nested_secret(nested, "CANVA_CLIENT_SECRET"), "client-secret")
        self.assertEqual(canva._find_nested_secret(nested, "CANVA_REDIRECT_URI"), "https://example.test/")

    def test_unknown_nested_setting_is_not_found(self):
        self.assertIsNone(canva._find_nested_secret({"other": {"KEY": "value"}}, "CANVA_CLIENT_ID"))

    def test_redirect_uri_uses_builtin_app_url_when_not_set(self):
        self.assertEqual(
            canva._setting_with_source("CANVA_REDIRECT_URI"),
            (
                "https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/",
                "built-in app URL",
            ),
        )

    def test_redirect_uri_ignores_stale_secret_override(self):
        canva.st.secrets = {
            "CANVA_REDIRECT_URI": "https://old-deployment.example/"
        }
        self.assertEqual(
            canva._setting_with_source("CANVA_REDIRECT_URI"),
            (
                "https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/",
                "built-in app URL",
            ),
        )
        canva.st.secrets = {}

    def test_only_client_credentials_are_required(self):
        self.assertEqual(
            canva._CANVA_SETTING_NAMES,
            ("CANVA_CLIENT_ID", "CANVA_CLIENT_SECRET"),
        )

    def test_empty_credentials_are_not_accepted(self):
        self.assertEqual(canva.get_missing_settings(), [
            "CANVA_CLIENT_ID", "CANVA_CLIENT_SECRET"
        ])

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
