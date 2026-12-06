from __future__ import annotations

import unittest

from ai_market_news.collector_common import CollectorError, classify_collection_error
from ai_market_news.micron_newsroom_adapter import is_release_link, parse_micron_newsroom_index

NEWSROOM_URL = "https://www.micron.com/about/press/news"

# Synthetic markup modelled on the link shapes visible on the live newsroom index on
# 2026-12-06 (newsroom article slugs and investors.micron.com /news/press-release/ pages).
# It is not a captured copy of the page; a live run is still required to confirm.
CURRENT_NEWSROOM_HTML = b"""
<html><body>
  <h2>Latest news</h2>
  <div class='card'>
    <h3>Micron Expands AI PC Memory Portfolio</h3>
    <span>December 1, 2026</span>
    <a href='/about/press/news/micron-expands-ai-pc-memory-portfolio'>Read article</a>
  </div>
  <div class='card'>
    <h3>Micron Technology to Report Fiscal First Quarter Results on December 17, 2026</h3>
    <span>November 19, 2026</span>
    <a href='https://investors.micron.com/news/press-release/2026/Micron-Technology-to-Report-Fiscal-First-Quarter-Results-on-December-17-2026/default.aspx'>Read article</a>
  </div>
  <div class='card'>
    <h3>Micron Announces Participation in Investor Events</h3>
    <span>November 12, 2026</span>
    <a href='https://investors.micron.com/news/press-release/2026/Micron-Announces-Participation-in-Investor-Events/default.aspx'>Read article</a>
  </div>
  <div class='card'>
    <h3>Micron Announces Participation in Investor Events</h3>
    <span>November 12, 2026</span>
    <a href='https://investors.micron.com/news/press-release/2026/Micron-Announces-Participation-in-Investor-Events/default.aspx'>Read article</a>
  </div>
  <a href='/about/press/news?page=2'>Next page</a>
  <a href='/about/press/news'>Newsroom</a>
</body></html>
"""


class MicronNewsroomLinkShapeTests(unittest.TestCase):
    def test_accepts_reviewed_release_link_shapes(self) -> None:
        for href in (
            "/news-releases/news-release-details/micron-first-release",
            "https://investors.micron.com/news/press-release/2026/Micron-Announces-Board-of-Directors-Retirement/default.aspx",
            "/about/press/news/micron-expands-ai-pc-memory-portfolio",
        ):
            with self.subTest(href=href):
                self.assertTrue(is_release_link(href))

    def test_rejects_index_pagination_and_unrelated_links(self) -> None:
        for href in (
            "/about/press/news",
            "/about/press/news/",
            "/about/press/news?page=2",
            "/about/press/news/a/b",
            "/news/press-release/2026/x/default.aspx?x=1",
            "/products/memory",
            "https://investors.micron.com/latest-news-english",
        ):
            with self.subTest(href=href):
                self.assertFalse(is_release_link(href))

    def test_current_newsroom_shape_yields_entries(self) -> None:
        entries = parse_micron_newsroom_index(CURRENT_NEWSROOM_HTML, index_url=NEWSROOM_URL)
        self.assertEqual(len(entries), 3)
        self.assertEqual(entries[0]["link"], "https://www.micron.com/about/press/news/micron-expands-ai-pc-memory-portfolio")
        self.assertEqual(entries[0]["published"], "December 1, 2026")
        self.assertEqual(entries[1]["title"], "Micron Technology to Report Fiscal First Quarter Results on December 17, 2026")
        self.assertEqual(entries[1]["published"], "November 19, 2026")
        self.assertTrue(all(entry["identifier"] == entry["link"] for entry in entries))

    def test_date_inside_headline_is_not_publication_date(self) -> None:
        body = b"""<div><span>November 19, 2026</span>
        <h3>Micron Technology to Report Fiscal First Quarter Results on December 17, 2026</h3>
        <a href='https://investors.micron.com/news/press-release/2026/Micron-Results-Date/default.aspx'>Read article</a></div>"""
        entries = parse_micron_newsroom_index(body, index_url=NEWSROOM_URL)
        self.assertEqual(entries[0]["published"], "November 19, 2026")

    def test_conflicting_duplicate_link_fails_closed(self) -> None:
        body = CURRENT_NEWSROOM_HTML.replace(
            b"<h3>Micron Announces Participation in Investor Events</h3>\n    <span>November 12, 2026</span>\n    <a href='https://investors.micron.com/news/press-release/2026/Micron-Announces-Participation-in-Investor-Events/default.aspx'>Read article</a>\n  </div>\n</body>",
            b"",
        )
        body = body.replace(b"<span>November 12, 2026</span>", b"<span>November 13, 2026</span>", 1)
        with self.assertRaisesRegex(CollectorError, "duplicate Micron newsroom release link"):
            parse_micron_newsroom_index(body, index_url=NEWSROOM_URL)

    def test_empty_index_reports_bounded_reason(self) -> None:
        with self.assertRaises(CollectorError) as caught:
            parse_micron_newsroom_index(b"<html><body><h2>Latest news</h2></body></html>", index_url=NEWSROOM_URL)
        self.assertEqual(classify_collection_error(caught.exception), "no_entries_parsed")


if __name__ == "__main__":
    unittest.main()
