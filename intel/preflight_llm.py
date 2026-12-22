"""Preflight report for the LLM summarizer backends."""

from __future__ import annotations

import shutil
import socket


def _port_open(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def check_llm(settings: dict) -> tuple[bool, str]:
    """Report which LLM backend will be used and whether it is reachable.

    The cc-switch gateway on 15721 only exists when `cc-switch` is running;
    without it and without ANTHROPIC_API_KEY, provider=auto silently falls back
    to the template report (no LLM translation or summary).
    """
    llm = settings.get("llm", {})
    provider = str(llm.get("provider", "auto")).lower()
    claude_bin = shutil.which(str(llm.get("claude_bin", "claude")))
    host = str(llm.get("preflight_host", "127.0.0.1"))
    port = int(llm.get("preflight_port", 15721))
    cc_up = _port_open(host, port)
    claude_ok = claude_bin is not None

    if provider == "none":
        return False, "LLM 已禁用（provider=none），报告只会是确定性模板，无中文摘要"
    if provider == "anthropic":
        if __import__("os").getenv("ANTHROPIC_API_KEY"):
            return True, "LLM：Anthropic API 已配置（ANTHROPIC_API_KEY）"
        return False, "LLM：provider=anthropic 但未设置 ANTHROPIC_API_KEY，摘要会降级"
    if provider == "claude-cli":
        if not claude_ok:
            return False, "LLM：未找到 claude 命令，无法生成中文摘要"
        if not cc_up:
            return False, (
                f"LLM：claude-cli 需要 cc-switch 网关 {host}:{port}，当前不可达。"
                "请先启动 cc-switch（或 `cc-switch daemon start`），否则报告会降级为无摘要模板。"
            )
        return True, f"LLM：cc-switch 网关 {host}:{port} 可达，将用 claude-cli 生成中文摘要"

    # auto
    if claude_ok and cc_up:
        return True, f"LLM：cc-switch 网关 {host}:{port} 可达，将用 claude-cli 生成中文摘要"
    if __import__("os").getenv("ANTHROPIC_API_KEY"):
        return True, "LLM：未检测到 cc-switch，将回退到 Anthropic API（ANTHROPIC_API_KEY）"
    if claude_ok:
        return True, (
            f"LLM：未检测到 cc-switch 网关 {host}:{port}，将尝试 claude-cli 直连；"
            "若本机 claude 依赖 cc-switch 鉴权，可能降级。建议先启动 cc-switch。"
        )
    return False, "LLM：既无 cc-switch 网关也无 claude/ANTHROPIC_API_KEY，报告将降级为模板"
