import unittest
from unittest.mock import MagicMock, patch
from scraper.crawler import WebCrawler
from scraper.engines.base import BaseScraperEngine
from scraper.router import ScraperRouter

class DummyEngine(BaseScraperEngine):
    def __init__(self, page_items_map=None):
        self.page_items_map = page_items_map or {}

    def scrape(self, url: str, **kwargs):
        return self.page_items_map.get(url, [])

class TestWebCrawler(unittest.TestCase):
    def setUp(self):
        self.crawler = WebCrawler()

    def test_normalize_url(self):
        self.assertEqual(
            self.crawler.normalize_url("https://books.toscrape.com/catalogue/page-1.html#section"),
            "https://books.toscrape.com/catalogue/page-1.html"
        )
        self.assertEqual(
            self.crawler.normalize_url("  https://books.toscrape.com/index.html   "),
            "https://books.toscrape.com/index.html"
        )

    def test_is_valid_url(self):
        base = "books.toscrape.com"
        # Same domain
        self.assertTrue(self.crawler.is_valid_url("https://books.toscrape.com/page-1", base))
        self.assertTrue(self.crawler.is_valid_url("http://books.toscrape.com/catalogue/book", base))
        # Different domain
        self.assertFalse(self.crawler.is_valid_url("https://otherdomain.com/page-1", base))
        self.assertFalse(self.crawler.is_valid_url("https://sub.books.toscrape.com/page-1", base))
        # Non http/https
        self.assertFalse(self.crawler.is_valid_url("ftp://books.toscrape.com/file", base))
        # Static media files
        self.assertFalse(self.crawler.is_valid_url("https://books.toscrape.com/images/cover.jpg", base))
        self.assertFalse(self.crawler.is_valid_url("https://books.toscrape.com/doc.pdf", base))
        self.assertFalse(self.crawler.is_valid_url("https://books.toscrape.com/style.css", base))

    def test_extract_links(self):
        html = """
        <html>
        <body>
            <a href="/catalogue/page-2.html">Next Page</a>
            <a href="book-1.html#reviews">Book 1</a>
            <a href="https://external.com/about">External</a>
            <a href="mailto:info@books.com">Email</a>
            <a href="/catalogue/page-2.html">Duplicate link</a>
            <a href="/images/banner.png">Banner</a>
        </body>
        </html>
        """
        links = self.crawler.extract_links(html, "https://books.toscrape.com/catalogue/index.html", "books.toscrape.com")
        expected = [
            "https://books.toscrape.com/catalogue/page-2.html",
            "https://books.toscrape.com/catalogue/book-1.html"
        ]
        self.assertEqual(links, expected)

    @patch("requests.Session.get")
    def test_bfs_crawl_depth_zero(self, mock_get):
        origin_html = """
        <html><body>
            <a href="page-1.html">Page 1</a>
        </body></html>
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.apparent_encoding = "utf-8"
        mock_response.content = origin_html.encode("utf-8")
        mock_get.return_value = mock_response

        dummy_engine = DummyEngine({
            "https://books.toscrape.com/": [{"title": "Book from Origin", "price": "£10.00", "rating": "5"}]
        })
        mock_router = MagicMock(spec=ScraperRouter)
        mock_router.get_engine.return_value = dummy_engine

        crawler = WebCrawler(router=mock_router)
        items = crawler.crawl("https://books.toscrape.com/", max_depth=0)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Book from Origin")
        self.assertEqual(mock_get.call_count, 1)

    @patch("requests.Session.get")
    def test_bfs_crawl_depth_one_and_cycle_prevention(self, mock_get):
        page_contents = {
            "https://books.toscrape.com/": """
                <html><body>
                    <a href="/page-a.html">Page A</a>
                    <a href="/page-b.html">Page B</a>
                </body></html>
            """,
            "https://books.toscrape.com/page-a.html": """
                <html><body>
                    <a href="/">Back to Origin (Cycle)</a>
                    <a href="/page-b.html">Page B</a>
                    <a href="/page-c.html">Page C (Depth 2 - should not be visited)</a>
                </body></html>
            """,
            "https://books.toscrape.com/page-b.html": """
                <html><body>
                    <a href="/">Back to Origin</a>
                </body></html>
            """
        }

        def mock_fetch(url, *args, **kwargs):
            resp = MagicMock()
            resp.status_code = 200
            resp.apparent_encoding = "utf-8"
            resp.content = page_contents[url].encode("utf-8")
            return resp

        mock_get.side_effect = mock_fetch

        dummy_engine = DummyEngine({
            "https://books.toscrape.com/": [{"title": "Book Origin"}],
            "https://books.toscrape.com/page-a.html": [{"title": "Book A"}],
            "https://books.toscrape.com/page-b.html": [{"title": "Book B"}, {"title": "Book Origin"}]
        })
        mock_router = MagicMock(spec=ScraperRouter)
        mock_router.get_engine.return_value = dummy_engine

        crawler = WebCrawler(router=mock_router)
        items = crawler.crawl("https://books.toscrape.com/", max_depth=1)

        self.assertEqual(mock_get.call_count, 3)
        titles = [i["title"] for i in items]
        self.assertEqual(sorted(titles), ["Book A", "Book B", "Book Origin"])

    @patch("requests.Session.get")
    def test_crawl_handles_request_error_and_preserves_other_pages(self, mock_get):
        origin_html = """
        <html><body>
            <a href="/page-a.html">Page A</a>
            <a href="/page-b.html">Page B</a>
        </body></html>
        """
        def mock_fetch(url, *args, **kwargs):
            if "page-a" in url:
                raise Exception("Transient 500 error after retries")
            resp = MagicMock()
            resp.status_code = 200
            resp.apparent_encoding = "utf-8"
            resp.content = origin_html.encode("utf-8")
            return resp

        mock_get.side_effect = mock_fetch

        dummy_engine = DummyEngine({
            "https://books.toscrape.com/": [{"title": "Origin Book"}],
            "https://books.toscrape.com/page-b.html": [{"title": "Book B"}]
        })
        mock_router = MagicMock(spec=ScraperRouter)
        mock_router.get_engine.return_value = dummy_engine

        crawler = WebCrawler(router=mock_router)
        items = crawler.crawl("https://books.toscrape.com/", max_depth=1)

        # Origin Book and Book B should still be returned even though Page A errored
        titles = [i["title"] for i in items]
        self.assertIn("Origin Book", titles)
        self.assertIn("Book B", titles)

    @patch("requests.Session.get")
    def test_keyboard_interrupt_preserves_partial_results(self, mock_get):
        call_count = 0
        def mock_fetch(url, *args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count > 1:
                raise KeyboardInterrupt()
            resp = MagicMock()
            resp.status_code = 200
            resp.apparent_encoding = "utf-8"
            resp.content = '<html><body><a href="/page-2.html">P2</a></body></html>'.encode("utf-8")
            return resp

        mock_get.side_effect = mock_fetch

        dummy_engine = DummyEngine({
            "https://books.toscrape.com/": [{"title": "Origin Book Before Interrupt"}]
        })
        mock_router = MagicMock(spec=ScraperRouter)
        mock_router.get_engine.return_value = dummy_engine

        crawler = WebCrawler(router=mock_router)
        items = crawler.crawl("https://books.toscrape.com/", max_depth=1)

        # Items from origin page should be preserved
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Origin Book Before Interrupt")

if __name__ == "__main__":
    unittest.main()
