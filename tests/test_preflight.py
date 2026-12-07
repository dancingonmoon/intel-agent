import unittest
from unittest.mock import patch

from intel.http import HttpResult
from intel.preflight import check_network


class NetworkPreflightTests(unittest.TestCase):
    def test_dead_proxy_fails_fast(self):
        settings = {"proxy": {"url": "socks5h://127.0.0.1:1"}}
        with patch("intel.preflight.fetch") as fetch:
            ok, detail = check_network(settings)
        self.assertFalse(ok)
        self.assertIn("代理/VPN", detail)
        fetch.assert_not_called()

    def test_core_feed_probe(self):
        settings = {"proxy": {"url": ""}}
        with patch(
            "intel.preflight.fetch",
            return_value=HttpResult(status=200, text="<rss/>", final_url="https://news.google.com/rss"),
        ):
            ok, detail = check_network(settings)
        self.assertTrue(ok)
        self.assertIn("网络可用", detail)

    def test_probe_failure_is_reported(self):
        settings = {"proxy": {"url": ""}}
        with patch(
            "intel.preflight.fetch",
            return_value=HttpResult(status=0, text="", final_url="", error="connection refused"),
        ):
            ok, detail = check_network(settings)
        self.assertFalse(ok)
        self.assertIn("无法访问任何核心新闻源", detail)

    def test_one_reachable_endpoint_is_enough(self):
        settings = {"proxy": {"url": ""}}
        results = [
            HttpResult(status=0, text="", final_url="", error="timeout"),
            HttpResult(status=200, text="<html/>", final_url="https://www.bing.com/news"),
            HttpResult(status=0, text="", final_url="", error="timeout"),
        ]
        with patch("intel.preflight.fetch", side_effect=results):
            ok, detail = check_network(settings)
        self.assertTrue(ok)
        self.assertIn("Bing News", detail)
        self.assertIn("不可达", detail)


if __name__ == "__main__":
    unittest.main()
