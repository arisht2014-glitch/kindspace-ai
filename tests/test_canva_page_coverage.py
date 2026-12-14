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

    def test_client_id_is_bound_to_confirmed_aurelora_canva_app(self):
        self.assertEqual(canva._setting_with_source("CANVA_CLIENT_ID"), (
            "OC-AaJu4sMuuEGs", "built-in Aurelora Canva app ID"
        ))

    def test_only_client_secret_is_required_from_streamlit(self):
        self.assertEqual(canva.get_missing_settings(), ["CANVA_CLIENT_SECRET"])

    def test_empty_client_secret_is_the_only_missing_credential(self):
        self.assertEqual(canva.get_missing_settings(), ["CANVA_CLIENT_SECRET"])

    def test_oauth_authorize_url_uses_canva_registered_single_redirect(self):
        from urllib.parse import parse_qs, urlparse

        original = canva.st.secrets
        canva.st.secrets = {
            "CANVA_CLIENT_ID": "test-client-id",
            "CANVA_CLIENT_SECRET": "test-client-secret",
        }
        try:
            url = canva.start_oauth()
            query = parse_qs(urlparse(url).query)
            self.assertEqual(query["client_id"], ["OC-AaJu4sMuuEGs"])
            self.assertEqual(
                query["redirect_uri"],
                ["https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/"],
            )
            self.assertEqual(query["response_type"], ["code"])
            self.assertEqual(query["code_challenge_method"], ["s256"])
        finally:
            canva.st.secrets = original

    def test_oauth_callback_sends_matching_redirect_uri_to_token_exchange(self):
        original_secrets = canva.st.secrets
        original_query = canva.st.query_params if hasattr(canva.st, "query_params") else None
        original_request = canva._token_request
        captured = {}
        canva.st.secrets = {
            "CANVA_CLIENT_ID": "test-client-id",
            "CANVA_CLIENT_SECRET": "test-client-secret",
        }
        verifier = "test-verifier-string-that-is-long-enough-to-be-valid"
        signed_state = canva._signed_oauth_state(verifier)
        canva.st.query_params = {"code": "auth-code", "state": signed_state}
        canva._token_request = lambda data: captured.update(data)
        try:
            self.assertTrue(canva.handle_oauth_callback())
            self.assertEqual(captured["code"], "auth-code")
            self.assertEqual(captured["code_verifier"], verifier)
            self.assertEqual(
                captured["redirect_uri"],
                "https://numberguessinggame-k54yvrmdximyeymanxav2o.streamlit.app/",
            )
        finally:
            canva.st.secrets = original_secrets
            if original_query is None:
                try:
                    del canva.st.query_params
                except AttributeError:
                    pass
            else:
                canva.st.query_params = original_query
            canva._token_request = original_request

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

    def test_rich_video_scene_preserves_teaching_points_example_and_interaction(self):
        section = canva._build_canva_slide_section({
            "heading": "Think before you share",
            "caption": "Check a post before forwarding it to friends.",
            "key_points": [
                "Look for the original source.",
                "Check the date and context.",
                "Compare with a trusted source.",
                "This fourth point should be trimmed.",
            ],
            "example": "A dramatic screenshot may be old or edited.",
            "interaction": "What would you check first?",
            "choices": ["Original source", "Number of likes", "Who shared it"],
            "visual_direction": "A student comparing a post with a trusted article.",
        })

        self.assertEqual(section["title"], "Think before you share")
        self.assertIn("Look for the original source.", section["points"])
        self.assertIn("Compare with a trusted source.", section["points"])
        self.assertTrue(any(point.startswith("Real-life example:") for point in section["points"]))
        interaction = next(point for point in section["points"] if point.startswith("Pause and participate:"))
        self.assertIn("What would you check first?", interaction)
        self.assertIn("A. Original source", interaction)
        self.assertIn("C. Who shared it", interaction)
        self.assertIn("Visual direction:", section["description"])

    def test_rich_video_scene_has_a_caption_fallback_when_points_are_missing(self):
        section = canva._build_canva_slide_section({
            "heading": "A useful reminder",
            "caption": "Pause, think and choose a helpful next step.",
        })
        self.assertEqual(
            section["points"],
            ["Pause, think and choose a helpful next step."],
        )


if __name__ == "__main__":
    unittest.main()
