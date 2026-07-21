from urllib.parse import urlparse
from scraper.engines.base import BaseScraperEngine
from scraper.engines.books_to_scrape import BooksToScrapeEngine
from scraper.engines.gemini import GeminiEngine
from scraper.logging_config import logger

class ScraperRouter:
    """Router strategy for selecting the appropriate scraping engine based on target URL."""

    def __init__(self):
        self._default_engine = GeminiEngine()
        self._books_engine = BooksToScrapeEngine()

    def get_engine(self, url: str) -> BaseScraperEngine:
        """Inspect URL domain and return matching scraper engine strategy."""
        netloc = urlparse(url).netloc.lower()
        if "books.toscrape.com" in netloc:
            logger.info("ScraperRouter: Selected BooksToScrapeEngine for books.toscrape.com")
            return self._books_engine
        
        logger.info("ScraperRouter: Selected GeminiEngine for general website URL")
        return self._default_engine
