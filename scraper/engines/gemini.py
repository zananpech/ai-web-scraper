import json
import os
import re
from typing import Any, Dict, List, Optional
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from scraper.engines.base import BaseScraperEngine
from scraper.logging_config import logger

# Load environment variables
load_dotenv()

class GeminiEngine(BaseScraperEngine):
    """Google Gemini AI powered scraper engine for universal website extraction."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def clean_html_for_llm(self, html_content: str) -> str:
        """Clean HTML content by stripping non-content elements to optimize LLM processing."""
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup(["script", "style", "header", "footer", "nav", "svg", "noscript", "iframe", "form", "button"]):
            tag.decompose()
        text_content = soup.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text_content.splitlines() if line.strip()]
        cleaned = "\n".join(lines[:2000])
        logger.info(f"Cleaned HTML: raw size {len(html_content)} chars -> cleaned {len(cleaned)} chars ({len(lines)} lines)")
        return cleaned

    def scrape(self, url: str, fields: Optional[List[str]] = None, api_key: Optional[str] = None, **kwargs: Any) -> List[Dict[str, Any]]:
        """Scrape page content using Google Gemini AI structured extraction."""
        target_fields = fields or ["title", "price", "rating"]
        active_api_key = api_key or self.api_key or os.getenv("GEMINI_API_KEY")

        logger.info(f"Starting GeminiEngine extraction for '{url}' with target fields: {target_fields}")

        if not active_api_key:
            logger.error("Gemini API key is required for GeminiEngine extraction")
            return []

        try:
            from google import genai
            from google.genai import types
        except ImportError:
            logger.error("'google-genai' package is not installed. Run 'uv sync' or 'pip install google-genai'.")
            return []

        # Fetch web page content if html_content not provided in kwargs
        html_content = kwargs.get("html_content")
        if not html_content:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            try:
                logger.info(f"Fetching page content from '{url}'...")
                res = requests.get(url, headers=headers, timeout=15)
                res.raise_for_status()
                logger.info(f"HTTP GET successful (status: {res.status_code}, size: {len(res.content)} bytes)")
                html_content = res.content.decode("utf-8", errors="ignore")
            except Exception as e:
                logger.error(f"Error fetching URL '{url}': {e}")
                return []

        client = genai.Client(api_key=active_api_key)
        cleaned_content = self.clean_html_for_llm(html_content)
        fields_str = ", ".join(target_fields)

        prompt = f"""
You are an expert web scraping data extraction assistant.
Extract all main product/item entries from the following web page text content.

Target URL: {url}
Required fields to extract per entry: {fields_str}

CRITICAL RULES:
1. Return ONLY a valid JSON array of objects.
2. Each object in the array MUST contain keys corresponding exactly to the requested fields: {fields_str}.
3. Do NOT include markdown formatting or extra explanatory text outside the JSON array.
4. Filter out any duplicate entries.

Web Page Text Content:
{cleaned_content}
"""

        try:
            logger.info("Sending request to Gemini API (model: gemini-2.5-flash)...")
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json"
                )
            )
            
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```(?:json)?\n?", "", raw_text)
                raw_text = re.sub(r"\n?```$", "", raw_text)

            items = json.loads(raw_text)
            if isinstance(items, list):
                seen = set()
                deduped = []
                for item in items:
                    item_key = json.dumps(item, sort_keys=True)
                    if item_key not in seen:
                        seen.add(item_key)
                        deduped.append(item)
                logger.info(f"GeminiEngine successfully extracted {len(deduped)} unique items")
                return deduped

            logger.warning("GeminiEngine received non-list JSON response")
            return items

        except Exception as e:
            logger.error(f"Error during Gemini AI extraction: {e}")
            return []
