from typing import Tuple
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

    def get_engine_info(self, url: str) -> Tuple[BaseScraperEngine, str]:
        """Inspect URL domain and return matching scraper engine alongside human-readable description."""
        netloc = urlparse(url).netloc.lower()
        if "books.toscrape.com" in netloc:
            desc = "BooksToScrapeEngine (Rule-based CSS selectors for books.toscrape.com)"
            logger.info(f"ScraperRouter: Selected {desc}")
            return self._books_engine, desc
        
        desc = "GeminiEngine (Google Gemini AI gemini-2.5-flash)"
        logger.info(f"ScraperRouter: Selected {desc}")
        return self._default_engine, desc

    def get_engine(self, url: str) -> BaseScraperEngine:
        """Inspect URL domain and return matching scraper engine strategy."""
        engine, _ = self.get_engine_info(url)
        return engine
