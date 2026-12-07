"""Preflight: primary channels (Google News, Telegram) must be reachable."""

from __future__ import annotations

import socket
import time
from urllib.parse import urlsplit

from .http import fetch

PROBES = {
    "google": ("Google News", "https://news.google.com/rss"),
    "telegram": ("Telegram", "https://t.me/s/CNewsDaily"),
    "bing": ("Bing News", "https://www.bing.com/news"),
}


def _probe(url: str, settings: dict, attempts: int = 2, timeout: int = 6) -> tuple[bool, str]:
    last = ""
    for attempt in range(attempts):
        result = fetch(url, settings, timeout=timeout, retries=0)
        if result.ok:
            return True, ""
        last = result.error or f"HTTP {result.status}"
        if attempt + 1 < attempts:
            time.sleep(1.0)
    return False, last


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

    status: dict[str, tuple[bool, str]] = {}
    for key, (_, url) in PROBES.items():
        attempts = 1 if key == "bing" else 2
        status[key] = _probe(url, settings, attempts=attempts)

    google_ok = status["google"][0]
    telegram_ok = status["telegram"][0]
    available = [PROBES[key][0] for key in ("google", "telegram", "bing") if status[key][0]]
    unavailable = [
        f"{PROBES[key][0]}（{status[key][1]}）"
        for key in ("google", "telegram", "bing")
        if not status[key][0]
    ]

    if google_ok and telegram_ok:
        detail = "核心渠道可用：" + "、".join(available)
        if unavailable:
            detail += "；但不可达：" + "；".join(unavailable)
        return True, detail
    if google_ok or telegram_ok:
        return True, (
            "部分核心渠道可用：" + "、".join(available)
            + "；不可达：" + "；".join(unavailable)
            + "。建议确认 VPN/节点后再开始，避免报告缺少主要来源。"
        )
    return False, (
        "Google News 与 Telegram 均不可达（"
        + "；".join(unavailable)
        + "）。仅靠 Bing/百度不足以支撑本主题，请先确认 VPN 已打开并换到可用节点；"
        "确认无误可加 --skip-network-check。"
    )
