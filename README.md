# AI Web Scraping Tool with Gemini AI

A modular, extensible product web scraping framework built with Python, BeautifulSoup, and **Google Gemini AI**, packaged with `uv`.

## Architecture & Design

The project uses an object-oriented **Strategy Pattern** architecture:

![System Architecture Diagram](assets/architecture_diagram.png)

```text
scraper/
├── __init__.py               # Top-level API exports
├── logging_config.py          # Centralized logger writing to stderr
├── router.py                 # ScraperRouter strategy selection
├── cli.py                    # Interactive console CLI entrypoint
└── engines/
    ├── __init__.py           # Engine exports
    ├── base.py               # Abstract Base Class BaseScraperEngine
    ├── books_to_scrape.py    # Rule-based BeautifulSoup engine
    └── gemini.py             # Gemini AI engine with HTML preprocessing
```

### Key Components

- **`BaseScraperEngine`**: Abstract base class enforcing the standard `scrape(url, **kwargs)` contract.
- **`BooksToScrapeEngine`**: Specialized rule-based engine parsing `books.toscrape.com` with BeautifulSoup.
- **`GeminiEngine`**: Universal engine using Google Gemini AI (`gemini-2.5-flash`) for arbitrary web pages.
- **`ScraperRouter`**: Inspects target URLs and automatically selects the optimal engine strategy.
- **`logging_config`**: Structured logging routed strictly to `sys.stderr` so stdout remains clean for JSON output.

---

## Features

- **Generic Product Schema**: Standardized output across engines: `title`, `price`, `rating`.
- **Auto-Routing Strategy**:
  - `books.toscrape.com` URLs route to `BooksToScrapeEngine`.
  - External website URLs route to `GeminiEngine`.
- **Interactive Console Input**: Prompt for target URL and optional custom extraction fields.
- **Deduplication**: Automatically filters out duplicate product entries.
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

### Example 1: `books.toscrape.com` (BeautifulSoup Engine)

```text
Enter the URL to scrape (default: https://books.toscrape.com/): https://books.toscrape.com/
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

### Example 2: External Websites (Gemini AI Engine)

```text
Enter the URL to scrape (default: https://books.toscrape.com/): https://quotes.toscrape.com/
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
