import json
import os
import sys
from dotenv import load_dotenv
from scraper.engines.gemini import GeminiEngine
from scraper.logging_config import logger
from scraper.router import ScraperRouter

load_dotenv()

def main():
    """Main CLI entrypoint for interactive web scraping tool."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    try:
        user_url = input("Enter the URL to scrape (default: https://books.toscrape.com/): ").strip()
    except (EOFError, KeyboardInterrupt):
        sys.exit(0)
        
    if not user_url:
        user_url = "https://books.toscrape.com/"

    logger.info(f"Target URL: {user_url}")
    router = ScraperRouter()
    engine = router.get_engine(user_url)

    kwargs = {}
    if isinstance(engine, GeminiEngine):
        try:
            fields_input = input("Enter target fields to extract sepboarated by commas (default: title, price, rating): ").strip()
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)

        if fields_input:
            fields = [f.strip() for f in fields_input.split(",") if f.strip()]
        else:
            fields = ["title", "price", "rating"]
        kwargs["fields"] = fields

        # Load GEMINI_API_KEY directly from environment/.env
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.error("GEMINI_API_KEY is missing from environment or .env file. Please set GEMINI_API_KEY in your .env file.")
            sys.exit(1)
        kwargs["api_key"] = api_key

    results = engine.scrape(user_url, **kwargs)
    print(json.dumps(results, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
