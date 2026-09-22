import json
from collections import deque
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urldefrag, urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
from scraper.logging_config import logger
from scraper.router import ScraperRouter

# File extensions to ignore during web crawling
EXCLUDED_EXTENSIONS = (
    ".pdf", ".zip", ".tar", ".gz", ".rar", ".7z",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
    ".mp3", ".mp4", ".avi", ".mov", ".wav",
    ".css", ".js", ".json", ".xml"
)

class WebCrawler:
    """Breadth-First Search (BFS) web crawler that discovers same-domain URLs,
    tracks visited pages, and orchestrates product item scraping via ScraperRouter.
    """

    def __init__(self, router: Optional[ScraperRouter] = None, timeout: int = 15):
        self.router = router or ScraperRouter()
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        
        # Configure resilient HTTP session with exponential backoff retries
        retry_strategy = Retry(
            total=3,
            backoff_factor=1.0,
            status_forcelist=[429, 500, 502, 503, 504],
            raise_on_status=False
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session = requests.Session()
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def normalize_url(self, url: str) -> str:
        """Strip fragment identifiers and normalize whitespace."""
        clean_url, _ = urldefrag(url.strip())
        return clean_url

    def is_valid_url(self, url: str, base_domain: str) -> bool:
        """Verify that the URL is HTTP/HTTPS, matches base domain, and is not a static media file."""
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False

        if parsed.netloc.lower() != base_domain.lower():
            return False

        path_lower = parsed.path.lower()
        if any(path_lower.endswith(ext) for ext in EXCLUDED_EXTENSIONS):
            return False

        return True

    def extract_links(self, html_content: str, current_url: str, base_domain: str) -> List[str]:
        """Extract and normalize all same-domain hyperlinks from HTML content."""
        soup = BeautifulSoup(html_content, "html.parser")
        discovered_urls: List[str] = []
        seen: Set[str] = set()

        for a_tag in soup.find_all("a", href=True):
            raw_href = a_tag["href"].strip()
            if not raw_href or raw_href.startswith(("#", "mailto:", "javascript:", "tel:")):
                continue

            full_url = urljoin(current_url, raw_href)
            normalized = self.normalize_url(full_url)

            if normalized not in seen and self.is_valid_url(normalized, base_domain):
                seen.add(normalized)
                discovered_urls.append(normalized)

        return discovered_urls

    def crawl(
        self,
        origin_url: str,
        max_depth: int = 0,
        **kwargs: Any
    ) -> List[Dict[str, Any]]:
        """Perform a Breadth-First Search crawl starting from origin_url up to max_depth.
        
        Args:
            origin_url: The starting URL for the crawl.
            max_depth: Maximum BFS distance from origin (0 = origin page only, 1 = origin + direct links, etc.).
            **kwargs: Additional parameters forwarded to the scraping engines (e.g., fields, api_key).
            
        Returns:
            Globally deduplicated list of scraped item dictionaries.
        """
        norm_origin = self.normalize_url(origin_url)
        base_domain = urlparse(norm_origin).netloc.lower()

        logger.info(f"Starting BFS crawl at '{norm_origin}' with max_depth={max_depth} (domain: '{base_domain}')")

        # Queue holds tuples of (url, depth)
        queue: deque = deque([(norm_origin, 0)])
        visited: Set[str] = {norm_origin}

        all_items: List[Dict[str, Any]] = []
        seen_item_keys: Set[str] = set()
        crawled_count = 0

        while queue:
            try:
                current_url, current_depth = queue.popleft()
                crawled_count += 1
                logger.info(f"[Crawling #{crawled_count}] Depth {current_depth}/{max_depth}: {current_url}")

                # Fetch page HTML once for both link extraction and item scraping
                try:
                    response = self.session.get(current_url, headers=self.headers, timeout=self.timeout)
                    response.raise_for_status()
                    encoding = getattr(response, "apparent_encoding", None)
                    if not isinstance(encoding, str):
                        encoding = getattr(response, "encoding", None)
                    if not isinstance(encoding, str):
                        encoding = "utf-8"
                    html_content = response.content.decode(encoding, errors="replace")
                except Exception as e:
                    logger.error(f"Failed to fetch '{current_url}': {e}")
                    continue

                # If depth allows, discover new links and enqueue them
                if current_depth < max_depth:
                    new_links = self.extract_links(html_content, current_url, base_domain)
                    logger.info(f"Discovered {len(new_links)} valid same-domain links on '{current_url}'")
                    for link in new_links:
                        if link not in visited:
                            visited.add(link)
                            queue.append((link, current_depth + 1))
                            logger.debug(f"Enqueued for depth {current_depth + 1}: {link}")

                # Extract items using the appropriate engine strategy
                engine = self.router.get_engine(current_url)
                page_items = engine.scrape(current_url, html_content=html_content, **kwargs)
                logger.info(f"Scraped {len(page_items)} items from '{current_url}'")

                # Global deduplication of extracted items
                for item in page_items:
                    item_key = json.dumps(item, sort_keys=True)
                    if item_key not in seen_item_keys:
                        seen_item_keys.add(item_key)
                        all_items.append(item)

            except KeyboardInterrupt:
                logger.warning(
                    f"Crawl interrupted by user (Ctrl+C). Preserving {len(all_items)} collected items from {crawled_count} page(s)."
                )
                break

        logger.info(
            f"BFS crawl finished: visited {crawled_count} pages, "
            f"extracted {len(all_items)} unique items in total."
        )
        return all_items
