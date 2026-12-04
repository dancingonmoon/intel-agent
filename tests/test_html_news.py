import unittest
from unittest.mock import patch

from intel.http import HttpResult
from intel.sources.html_news import fetch_listing


HTML = """
<div class="news__card">
  <div class="news__title"><a href="/news/item-1/">TETRA network launch in Kazakhstan</a></div>
  <div class="news__date">02.12.2026</div>
  <p class="news__description">A new TETRA network.</p>
</div>
"""


class HtmlNewsTests(unittest.TestCase):
    def test_extracts_title_link_date_and_snippet(self):
        entry = {
            "url": "https://example.com/news/",
            "source": "Example",
            "item_selector": "div.news__card",
            "title_selector": "div.news__title a",
            "link_selector": "div.news__title a[href]",
            "date_selector": "div.news__date",
            "desc_selector": "p.news__description",
        }
        with patch(
            "intel.sources.html_news.fetch",
            return_value=HttpResult(status=200, text=HTML, final_url=entry["url"]),
        ):
            result = fetch_listing(entry, {"http": {}})
        self.assertTrue(result.ok)
        self.assertEqual(len(result.articles), 1)
        article = result.articles[0]
        self.assertEqual(article.title, "TETRA network launch in Kazakhstan")
        self.assertEqual(article.url, "https://example.com/news/item-1/")
        self.assertEqual(article.published_at, "2026-12-02T00:00:00+00:00")
        self.assertIn("A new TETRA network", article.snippet)


if __name__ == "__main__":
    unittest.main()
