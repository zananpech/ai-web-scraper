from typing import Any, Dict, List
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
from scraper.engines.base import BaseScraperEngine
from scraper.logging_config import logger

RATING_MAP = {
    "One": "1",
    "Two": "2",
    "Three": "3",
    "Four": "4",
    "Five": "5"
}

class BooksToScrapeEngine(BaseScraperEngine):
    """Rule-based BeautifulSoup scraper engine for books.toscrape.com."""

    def __init__(self):
        retry_strategy = Retry(
            total=3,
            backoff_factor=1.0,
            status_forcelist=[429, 500, 502, 503, 504],
            raise_on_status=False
        )
        self.session = requests.Session()
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def parse_rating(self, article_tag: Any) -> str:
        """Extract numeric rating string from star-rating class."""
        star_elem = article_tag.find("p", class_="star-rating")
        if not star_elem:
            return "N/A"
        classes = star_elem.get("class", [])
        for cls in classes:
            if cls in RATING_MAP:
                return RATING_MAP[cls]
        return "N/A"

    def scrape(self, url: str, **kwargs: Any) -> List[Dict[str, Any]]:
        """Scrape product items from books.toscrape.com."""
        logger.info(f"Starting BooksToScrapeEngine extraction for '{url}'")
        
        html_content = kwargs.get("html_content")
        if not html_content:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            try:
                response = self.session.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                encoding = getattr(response, "apparent_encoding", None)
                if not isinstance(encoding, str):
                    encoding = getattr(response, "encoding", None)
                if not isinstance(encoding, str):
                    encoding = "utf-8"
                html_content = response.content.decode(encoding, errors="replace")
                logger.info(f"HTTP GET successful (status: {response.status_code}, size: {len(response.content)} bytes)")
            except Exception as e:
                logger.error(f"Error fetching URL '{url}': {e}")
                return []

        soup = BeautifulSoup(html_content, "html.parser")
        articles = soup.find_all("article", class_="product_pod")
        logger.info(f"Found {len(articles)} product elements on page")

        products = []
        seen_titles = set()

        for article in articles:
            h3_a = article.select_one("h3 a")
            if h3_a and h3_a.get("title"):
                title = h3_a.get("title").strip()
            elif h3_a:
                title = h3_a.text.strip()
            else:
                title = "Unknown Title"

            if title in seen_titles:
                logger.debug(f"Skipping duplicate title: {title}")
                continue
            seen_titles.add(title)

            price_elem = article.find("p", class_="price_color")
            price = price_elem.text.strip() if price_elem else "N/A"
            rating = self.parse_rating(article)

            # Generic product schema fields: title, price, rating
            product_info = {
                "title": title,
                "price": price,
                "rating": rating
            }
            products.append(product_info)

        logger.info(f"Extracted {len(products)} unique products from '{url}'")
        return products
