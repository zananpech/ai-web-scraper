# AI Web Scraping Tool with Gemini AI

A modular, extensible product web scraping framework built with Python, BeautifulSoup, and **Google Gemini AI**, packaged with `uv`.

## Architecture & Design

The project uses an object-oriented **Strategy Pattern** architecture:

![System Architecture Diagram](assets/architecture_diagram.png)

```text
scraper/
├── __init__.py               # Top-level API exports
├── logging_config.py          # Centralized logger writing to stderr
├── crawler.py                # Breadth-First Search (BFS) WebCrawler with retries
├── formatters.py             # JSON and CSV output serializers
├── router.py                 # ScraperRouter strategy selection and engine info
├── cli.py                    # Console CLI entrypoint (interactive & headless flags)
└── engines/
    ├── __init__.py           # Engine exports
    ├── base.py               # Abstract Base Class BaseScraperEngine
    ├── books_to_scrape.py    # Rule-based BeautifulSoup engine
    └── gemini.py             # Gemini AI engine with HTML preprocessing
```

### Key Components

- **`WebCrawler`**: Breadth-First Search crawler managing level-by-level queue traversal, domain boundary enforcement, `visited` set cycle prevention, and item extraction delegation.
- **`format_items`**: Utility supporting both `json` and `csv` export formats with automated header alignment and nested list flattening.
- **`BaseScraperEngine`**: Abstract base class enforcing the standard `scrape(url, **kwargs)` contract.
- **`BooksToScrapeEngine`**: Specialized rule-based engine parsing `books.toscrape.com` with BeautifulSoup.
- **`GeminiEngine`**: Universal engine using Google Gemini AI (`gemini-2.5-flash`) for arbitrary web pages.
- **`ScraperRouter`**: Inspects target URLs and automatically selects the optimal engine strategy with transparency banners.
- **`logging_config`**: Structured logging routed strictly to `sys.stderr` so stdout remains clean for JSON/CSV output.

---

## Features

- **Breadth-First Search (BFS) Web Crawler**: Discovers and queues internal links level by level up to user-specified `depth`.
- **HTTP Retries & Backoff**: Automatic exponential backoff retries on transient network errors and status codes `429`, `500`, `502`, `503`, `504`.
- **Partial Result Preservation**: If a page times out or the crawl is cancelled via `Ctrl+C`, collected items are safely preserved and returned rather than lost.
- **CSV and JSON Export**: Export to formatted JSON or tabular CSV (for Excel and Google Sheets) via `--format csv`.
- **Headless & Scriptable CLI**: Full command-line argument support (`--url`, `--depth`, `--format`, `--output`, `--fields`) for automated pipelines and cron jobs, with interactive fallback when run without flags.
- **Engine Transparency**: Human-readable active engine banner and crawl statistics logged to `sys.stderr`.
- **Cycle Prevention & Deduplication**: Maintains a `visited` set to avoid revisiting URLs and deduplicates scraped items across pages.
- **Same-Domain Boundary Enforcement**: Restricts crawler traversal strictly to the origin domain while ignoring static media files.
- **Generic Product Schema**: Standardized output across engines: `title`, `price`, `rating`.
- **HTML Preprocessing**: Strips DOM clutter (`<script>`, `<style>`, `<header>`, `<footer>`, `<nav>`, `<svg>`) before LLM analysis.

---

## Setup & Prerequisites

### 1. Installation via `uv`

Ensure [`uv`](https://github.com/astral-sh/uv) is installed. Sync project dependencies:

```bash
uv sync
```

### 2. Gemini API Key Configuration (For External Websites)

To scrape websites other than `books.toscrape.com`, configure a Gemini API Key in `.env`:

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Set your API key in `.env`:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   ```

---

## Usage

Run the scraper using `uv`:

```bash
uv run python scraper.py
```

Or via the installed package command:

```bash
uv run books-scraper
```

### CLI Command-Line Arguments (Non-Interactive / Headless Mode)

You can pass arguments to run headlessly without interactive prompts:

```bash
uv run books-scraper --url <URL> [--depth <N>] [--format json|csv] [--output <FILE>] [--fields <F1,F2,...>]
```

| Flag | Description | Default |
|---|---|---|
| `--url`, `-u` | Target website URL to scrape. If omitted, opens interactive prompts. | None |
| `--depth`, `-d` | Crawl depth (`0` = origin page only, `1` = origin + direct links, etc.). | `0` |
| `--format`, `-f` | Output format: `json` or `csv`. | `json` |
| `--output`, `-o` | Destination file path to save output. If omitted, prints to `stdout`. | `stdout` |
| `--fields` | Comma-separated fields to extract (for Gemini AI engine). | `title, price, rating` |

#### Example: Export Books to CSV File (Non-Interactive)

```bash
uv run books-scraper --url https://books.toscrape.com/ --depth 1 --format csv --output books_catalog.csv
```

---

### Interactive Mode (Default Fallback)

If run without `--url`, the tool prompts for parameters on `sys.stderr` while keeping `sys.stdout` pristine for piping:

### Example 1: `books.toscrape.com` (BFS Crawl at Depth 0 or 1)

```text
Enter the URL to scrape (default: https://books.toscrape.com/): https://books.toscrape.com/
Enter crawl depth (0 for single page, 1 for immediate links, default: 0): 0
```

**Standardized Output:**

```json
[
  {
    "title": "A Light in the Attic",
    "price": "£51.77",
    "rating": "3"
  },
  {
    "title": "Tipping the Velvet",
    "price": "£53.74",
    "rating": "1"
  }
]
```

### Example 2: External Websites (Gemini AI Engine with Crawling)

```text
Enter the URL to scrape (default: https://books.toscrape.com/): https://quotes.toscrape.com/
Enter crawl depth (0 for single page, 1 for immediate links, default: 0): 1
Enter target fields to extract separated by commas (default: title, price, rating): text, author, tags
```

**Custom Output:**

```json
[
  {
    "text": "“The world as we have created it is a process of our thinking. It cannot be changed without changing our thinking.”",
    "author": "Albert Einstein",
    "tags": ["change", "deep-thoughts", "thinking", "world"]
  }
]
```

---

## Running Tests

Execute the automated test suite with `uv`:

```bash
uv run python -m unittest discover -s tests -v
```

## Tested Websites

The tool has been tested and verified on the following websites:

- [books.toscrape.com](https://books.toscrape.com/) — *Rule-based engine demo (`BooksToScrapeEngine`)*
- [quotes.toscrape.com](https://quotes.toscrape.com/) — *AI-powered engine with custom fields (`text`, `author`, `tags`)*
- [sandbox.oxylabs.io/products](https://sandbox.oxylabs.io/products) — *E-commerce product extraction*
- [ca.finance.yahoo.com](https://ca.finance.yahoo.com/) — *Dynamic web content extraction*

> 💡 Find additional benchmark target sites at [ScrapingBee's Scraper Sites Directory](https://www.scrapingbee.com/blog/scraper-sites/#5-httpbinorg).

---

## Limitations

- **Public Websites Only**: Works strictly on public websites that do not employ anti-bot or CAPTCHA protections (e.g., Cloudflare, Akamai).
- **JavaScript SPAs**: Relies on standard HTTP requests; pages requiring complex client-side JavaScript hydration may require pre-rendered HTML payloads.
- **Gemini API Requirement**: External website scraping requires a valid `GEMINI_API_KEY` set in your `.env` file.
