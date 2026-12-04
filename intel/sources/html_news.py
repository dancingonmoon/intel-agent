"""Fetch a curated HTML news listing when a site has no RSS feed."""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from ..http import fetch
from .base import Article, SourceResult

_DATE_DDMMYYYY = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
_DATE_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def _parse_date(text: str) -> str:
    text = (text or "").strip()
    match = _DATE_DDMMYYYY.search(text)
    if match:
        day, month, year = (int(x) for x in match.groups())
        return f"{year:04d}-{month:02d}-{day:02d}T00:00:00+00:00"
    match = _DATE_ISO.search(text)
    if match:
        year, month, day = (int(x) for x in match.groups())
        return f"{year:04d}-{month:02d}-{day:02d}T00:00:00+00:00"
    return ""


def fetch_listing(entry: dict, settings: dict) -> SourceResult:
    url = str(entry.get("url") or "").strip()
    source = str(entry.get("source") or urlparse(url).hostname or "HTML")
    if not url:
        return SourceResult(source=source, articles=[], ok=False, error="missing html_news url")

    result = fetch(url, settings)
    if not result.ok:
        return SourceResult(
            source=source,
            articles=[],
            ok=False,
            error=f"html_news fetch failed: {result.error or result.status}",
            duration_ms=result.duration_ms,
        )

    soup = BeautifulSoup(result.text, "lxml")
    item_selector = str(entry.get("item_selector") or "article")
    title_selector = str(entry.get("title_selector") or "")
    link_selector = str(entry.get("link_selector") or "a[href]")
    date_selector = str(entry.get("date_selector") or "")
    desc_selector = str(entry.get("desc_selector") or "")
    limit = int(entry.get("limit") or 30)

    articles: list[Article] = []
    for node in soup.select(item_selector)[:limit]:
        link = node.select_one(link_selector) if link_selector else node.find("a", href=True)
        if link is None or not link.get("href"):
            continue
        title_node = node.select_one(title_selector) if title_selector else link
        title = (title_node.get_text(" ", strip=True) if title_node else "").strip()
        href = urljoin(url, str(link.get("href")))
        if not title or len(title) < 8 or href.startswith(("javascript:", "mailto:")):
            continue
        date_node = node.select_one(date_selector) if date_selector else None
        published = _parse_date(date_node.get_text(" ", strip=True) if date_node else "")
        desc_node = node.select_one(desc_selector) if desc_selector else None
        snippet = (desc_node.get_text(" ", strip=True) if desc_node else node.get_text(" ", strip=True))[:1000]
        articles.append(
            Article(
                title=title[:300],
                url=href,
                source=source,
                source_kind="web",
                published_at=published,
                snippet=snippet,
                lang="",
                query=url,
            )
        )

    return SourceResult(source=source, articles=articles, ok=True, duration_ms=result.duration_ms)
