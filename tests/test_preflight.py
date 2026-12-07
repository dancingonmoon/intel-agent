import unittest
from unittest.mock import patch

from intel.preflight import PROBES, check_network


def _probe_by_url(ok_keys):
    def fake(url, settings, attempts=2, timeout=6):
        for key, (_, probe_url) in PROBES.items():
            if probe_url == url:
                return (True, "") if key in ok_keys else (False, "timeout")
        return False, "unknown"

    return fake


class NetworkPreflightTests(unittest.TestCase):
    def test_dead_proxy_fails_fast(self):
        settings = {"proxy": {"url": "socks5h://127.0.0.1:1"}}
        with patch("intel.preflight.fetch") as fetch:
            ok, detail = check_network(settings)
        self.assertFalse(ok)
        self.assertIn("代理/VPN", detail)
        fetch.assert_not_called()

    def test_google_and_telegram_are_enough(self):
        settings = {"proxy": {"url": ""}}
        with patch("intel.preflight._probe", side_effect=_probe_by_url({"google", "telegram"})):
            ok, detail = check_network(settings)
        self.assertTrue(ok)
        self.assertIn("核心渠道可用", detail)
        self.assertIn("Bing News", detail)

    def test_bing_alone_is_not_enough(self):
        settings = {"proxy": {"url": ""}}
        with patch("intel.preflight._probe", side_effect=_probe_by_url({"bing"})):
            ok, detail = check_network(settings)
        self.assertFalse(ok)
        self.assertIn("仅靠 Bing/百度不足", detail)

    def test_one_primary_channel_passes_with_warning(self):
        settings = {"proxy": {"url": ""}}
        with patch("intel.preflight._probe", side_effect=_probe_by_url({"google"})):
            ok, detail = check_network(settings)
        self.assertTrue(ok)
        self.assertIn("部分核心渠道可用", detail)
        self.assertIn("建议确认 VPN", detail)

    def test_all_fail(self):
        settings = {"proxy": {"url": ""}}
        with patch("intel.preflight._probe", side_effect=_probe_by_url(set())):
            ok, detail = check_network(settings)
        self.assertFalse(ok)
        self.assertIn("Google News 与 Telegram 均不可达", detail)


if __name__ == "__main__":
    unittest.main()
