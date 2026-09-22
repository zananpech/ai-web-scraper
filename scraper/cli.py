import argparse
import os
import sys
from typing import List, Optional
from dotenv import load_dotenv
from scraper.crawler import WebCrawler
from scraper.engines.gemini import GeminiEngine
from scraper.formatters import format_items
from scraper.logging_config import logger
from scraper.router import ScraperRouter

load_dotenv()

def prompt_input(prompt_text: str) -> str:
    """Prompt the user via sys.stderr so sys.stdout remains clean for piped output."""
    sys.stderr.write(prompt_text)
    sys.stderr.flush()
    line = sys.stdin.readline()
    if not line:
        raise EOFError
    return line.strip()

def build_parser() -> argparse.ArgumentParser:
    """Construct command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="books-scraper",
        description="Modular web scraping tool with rule-based BFS crawling and Gemini AI extraction."
    )
    parser.add_argument(
        "--url", "-u",
        type=str,
        default=None,
        help="Target website URL to scrape. If omitted, tool enters interactive prompt mode."
    )
    parser.add_argument(
        "--depth", "-d",
        type=int,
        default=None,
        help="Crawl depth (0 = origin page only, 1 = origin + direct links, etc., default: 0)."
    )
    parser.add_argument(
        "--format", "-f",
        choices=["json", "csv"],
        default="json",
        help="Output serialization format: json (default) or csv."
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Destination file path to save scraped items. If omitted, outputs to stdout."
    )
    parser.add_argument(
        "--fields",
        type=str,
        default=None,
        help="Comma-separated field names for Gemini extraction (default: title, price, rating)."
    )
    return parser

def main(args_list: Optional[List[str]] = None):
    """Main CLI entrypoint supporting both non-interactive flags and interactive fallback."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = build_parser()
    args = parser.parse_args(args_list)

    format_type = args.format or "json"
    output_path = args.output

    # Non-interactive mode when --url is provided
    if args.url:
        user_url = args.url.strip()
        crawl_depth = max(0, args.depth if args.depth is not None else 0)
        fields_input = args.fields.strip() if args.fields else ""
    else:
        # Interactive fallback mode
        try:
            user_url = prompt_input("Enter the URL to scrape (default: https://books.toscrape.com/): ")
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)
            
        if not user_url:
            user_url = "https://books.toscrape.com/"

        try:
            depth_input = prompt_input("Enter crawl depth (0 for single page, 1 for immediate links, default: 0): ")
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)

        crawl_depth = 0
        if depth_input:
            try:
                crawl_depth = int(depth_input)
                if crawl_depth < 0:
                    logger.warning(f"Invalid negative depth '{depth_input}'. Defaulting crawl depth to 0.")
                    crawl_depth = 0
            except ValueError:
                logger.warning(f"Invalid non-integer depth '{depth_input}'. Defaulting crawl depth to 0.")
                crawl_depth = 0
        elif args.depth is not None:
            crawl_depth = max(0, args.depth)

        fields_input = args.fields.strip() if args.fields else ""

    logger.info(f"Target URL: {user_url} (Crawl Depth: {crawl_depth}, Format: {format_type})")
    
    router = ScraperRouter()
    engine, engine_desc = router.get_engine_info(user_url)

    # Engine transparency: Display informative banner on sys.stderr
    sys.stderr.write(f"[Engine Active] {engine_desc}\n")
    sys.stderr.flush()

    kwargs = {}
    if isinstance(engine, GeminiEngine):
        if not fields_input and not args.url:
            try:
                fields_input = prompt_input("Enter target fields to extract separated by commas (default: title, price, rating): ")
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

    crawler = WebCrawler(router=router)
    results = crawler.crawl(user_url, max_depth=crawl_depth, **kwargs)

    # Summary report to sys.stderr
    sys.stderr.write(f"[Summary] Crawled up to depth {crawl_depth} | Collected {len(results)} unique item(s)\n")
    sys.stderr.flush()

    formatted_output = format_items(results, format_type=format_type)

    if output_path:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(formatted_output)
            sys.stderr.write(f"Results successfully saved to '{output_path}' ({format_type.upper()})\n")
            sys.stderr.flush()
        except Exception as e:
            logger.error(f"Failed to write output to '{output_path}': {e}")
            sys.exit(1)
    else:
        print(formatted_output)

if __name__ == "__main__":
    main()
