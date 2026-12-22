import unittest
from unittest.mock import patch

from intel.llm import _resolve_provider


class ProviderResolutionTests(unittest.TestCase):
    def test_auto_prefers_claude_cli_when_gateway_up(self):
        with patch("intel.llm.preflight", return_value=True):
            self.assertEqual(_resolve_provider("auto", "/bin/claude", "127.0.0.1", 15721)[0], "claude-cli")

    def test_auto_falls_back_to_direct_claude_cli_not_none(self):
        with patch("intel.llm.preflight", return_value=False), patch.dict("os.environ", {}, clear=False):
            provider, resolved = _resolve_provider("auto", "/bin/claude", "127.0.0.1", 15721)
        self.assertEqual(provider, "claude-cli")
        self.assertEqual(resolved, "auto:claude-cli-direct")

    def test_auto_uses_anthropic_key_without_cli(self):
        with patch("intel.llm.preflight", return_value=False), patch.dict(
            "os.environ", {"ANTHROPIC_API_KEY": "sk-test"}, clear=False
        ):
            self.assertEqual(_resolve_provider("auto", None, "127.0.0.1", 15721)[0], "anthropic")

    def test_auto_none_only_without_cli_and_key(self):
        with patch("intel.llm.preflight", return_value=False), patch.dict("os.environ", {}, clear=True):
            self.assertEqual(_resolve_provider("auto", None, "127.0.0.1", 15721)[0], "none")


if __name__ == "__main__":
    unittest.main()
