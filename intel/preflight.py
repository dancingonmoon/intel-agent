"""Fail fast when the proxy/VPN or a core news endpoint is unreachable."""

from __future__ import annotations

import socket
from urllib.parse import urlsplit

from .http import fetch

PROBE_URL = "https://news.google.com/rss"


def check_network(settings: dict) -> tuple[bool, str]:
    proxy = str(settings.get("proxy", {}).get("url", "") or "").strip()
    if proxy:
        parsed = urlsplit(proxy)
        try:
            port = parsed.port or (1080 if parsed.scheme.startswith("socks") else 8080)
        except ValueError:
            port = 0
        if not parsed.hostname or not port:
            return False, f"代理地址无法解析：{proxy}"
        try:
            with socket.create_connection((str(parsed.hostname), port), timeout=3):
                pass
        except OSError:
            return False, (
                f"代理/VPN 未运行：{parsed.hostname}:{port} 不可连接。"
                "请先打开 VPN，再运行 intel；确认无误可加 --skip-network-check。"
            )

    result = fetch(PROBE_URL, settings, timeout=8, retries=0)
    if not result.ok:
        detail = result.error or f"HTTP {result.status}"
        return False, (
            f"无法访问新闻源 {PROBE_URL}（{detail}）。"
            "请检查 VPN/代理后重试；确认无误可加 --skip-network-check。"
        )
    return True, "网络可用"
