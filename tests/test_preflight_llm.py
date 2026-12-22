import unittest

from intel.preflight_llm import check_llm
import intel.preflight_llm as mod


class LlmPreflightTests(unittest.TestCase):
    def test_auto_with_cc_switch_up(self):
        settings = {"llm": {"provider": "auto", "claude_bin": "claude", "preflight_host": "127.0.0.1", "preflight_port": 15721}}
        orig_open, orig_which = mod._port_open, mod.shutil.which
        mod._port_open = lambda h, p, timeout=1.5: True
        mod.shutil.which = lambda name: "/usr/bin/claude"
        try:
            ok, detail = check_llm(settings)
        finally:
            mod._port_open, mod.shutil.which = orig_open, orig_which
        self.assertTrue(ok)
        self.assertIn("15721", detail)
        self.assertIn("claude-cli", detail)

    def test_auto_with_cc_switch_down_warns(self):
        settings = {"llm": {"provider": "auto", "claude_bin": "claude", "preflight_host": "127.0.0.1", "preflight_port": 15721}}
        orig_open, orig_which = mod._port_open, mod.shutil.which
        mod._port_open = lambda h, p, timeout=1.5: False
        mod.shutil.which = lambda name: "/usr/bin/claude"
        try:
            ok, detail = check_llm(settings)
        finally:
            mod._port_open, mod.shutil.which = orig_open, orig_which
        self.assertTrue(ok)
        self.assertIn("cc-switch", detail)
        self.assertIn("降级", detail)


if __name__ == "__main__":
    unittest.main()
