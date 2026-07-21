from abc import ABC, abstractmethod
from typing import Any, Dict, List

class BaseScraperEngine(ABC):
    """Abstract Base Class defining the contract for web scraping engines."""

    @abstractmethod
    def scrape(self, url: str, **kwargs: Any) -> List[Dict[str, Any]]:
        """Scrape a target web page URL and return a list of extracted product item dictionaries.
        
        Each item dictionary contains generic product fields: 'title', 'price', 'rating'.
        """
        pass
