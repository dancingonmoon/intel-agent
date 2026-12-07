"""Fail fast when the proxy/VPN or all core news endpoints are unreachable."""

from __future__ import annotations

import socket
from urllib.parse import urlsplit

from .http import fetch

PROBES = (
    ("Google News", "https://news.google.com/rss"),
    ("Bing News", "https://www.bing.com/news"),
    ("Telegram", "https://t.me/s/CNewsDaily"),
)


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

    ok_sites: list[str] = []
    failures: list[str] = []
    for name, url in PROBES:
        result = fetch(url, settings, timeout=8, retries=0)
        if result.ok:
            ok_sites.append(name)
        else:
            failures.append(f"{name}: {result.error or 'HTTP ' + str(result.status)}")

    if ok_sites:
        detail = "网络可用：" + "、".join(ok_sites)
        if failures:
            detail += "；不可达：" + "；".join(failures)
        return True, detail
    return False, (
        "无法访问任何核心新闻源（" + "；".join(failures) + "）。"
        "请检查 VPN/代理后重试；确认无误可加 --skip-network-check。"
    )
