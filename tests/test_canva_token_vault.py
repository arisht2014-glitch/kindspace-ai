"""Tests for Aurelora's persistent Canva token vault configuration."""
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "modules" / "canva_token_vault.py"

fake_streamlit = types.ModuleType("streamlit")
fake_streamlit.secrets = {}
sys.modules.setdefault("streamlit", fake_streamlit)

fake_requests = types.ModuleType("requests")
class RequestException(Exception):
    pass
fake_requests.RequestException = RequestException
sys.modules.setdefault("requests", fake_requests)

spec = importlib.util.spec_from_file_location("aurelora_canva_token_vault", MODULE_PATH)
vault = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vault)


class CanvaTokenVaultTests(unittest.TestCase):
    def setUp(self):
        vault.st.secrets = {}

    def test_new_supabase_secret_key_is_only_sent_as_apikey(self):
        headers = vault._headers("sb_secret_test-key")
        self.assertEqual(headers["apikey"], "sb_secret_test-key")
        self.assertNotIn("Authorization", headers)

    def test_legacy_service_role_key_uses_bearer_header(self):
        key = "eyJhbGciOiJIUzI1NiJ9.legacy"
        headers = vault._headers(key)
        self.assertEqual(headers["apikey"], key)
        self.assertEqual(headers["Authorization"], "Bearer " + key)

    def test_prefer_header_is_preserved(self):
        headers = vault._headers("sb_secret_test-key", "return=minimal")
        self.assertEqual(headers["Prefer"], "return=minimal")

    def test_nested_secret_values_are_supported(self):
        vault.st.secrets = {
            "backend": {
                "SUPABASE_URL": "https://example.supabase.co",
            }
        }
        self.assertEqual(vault._secret("SUPABASE_URL"), "https://example.supabase.co")

    def test_missing_vault_settings_are_reported_by_name(self):
        with patch.dict("os.environ", {}, clear=True):
            vault.st.secrets = {}
            self.assertEqual(
                vault.missing_settings(),
                ["SUPABASE_URL", "SUPABASE_SECRET_KEY", "CANVA_TOKEN_ENCRYPTION_KEY"],
            )

    def test_complete_vault_settings_are_detected(self):
        vault.st.secrets = {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_SECRET_KEY": "sb_secret_test-key",
            "CANVA_TOKEN_ENCRYPTION_KEY": "example-fernet-key",
        }
        self.assertTrue(vault.is_configured())


if __name__ == "__main__":
    unittest.main()
