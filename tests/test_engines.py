import unittest
from scraper.engines.books_to_scrape import BooksToScrapeEngine, RATING_MAP
from scraper.engines.gemini import GeminiEngine
from scraper.router import ScraperRouter

SAMPLE_HTML = """
<!DOCTYPE html>
<html>
<body>
  <article class="product_pod">
    <h3><a href="catalogue/a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
    <div class="product_price">
      <p class="price_color">£51.77</p>
    </div>
    <p class="star-rating Three"></p>
  </article>
  <article class="product_pod">
    <h3><a href="catalogue/tipping-the-velvet_999/index.html" title="Tipping the Velvet">Tipping the Velvet</a></h3>
    <div class="product_price">
      <p class="price_color">£53.74</p>
    </div>
    <p class="star-rating One"></p>
  </article>
  <!-- Duplicate item -->
  <article class="product_pod">
    <h3><a href="catalogue/a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
    <div class="product_price">
      <p class="price_color">£51.77</p>
    </div>
    <p class="star-rating Three"></p>
  </article>
</body>
</html>
"""

class TestBooksToScrapeEngine(unittest.TestCase):
    def setUp(self):
        self.engine = BooksToScrapeEngine()

    def test_parse_rating(self):
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
        articles = soup.find_all("article", class_="product_pod")
        
        self.assertEqual(self.engine.parse_rating(articles[0]), "3")
        self.assertEqual(self.engine.parse_rating(articles[1]), "1")

    def test_scrape_with_html_content(self):
        items = self.engine.scrape("https://books.toscrape.com/", html_content=SAMPLE_HTML)
        self.assertEqual(len(items), 2)  # Duplicate skipped
        self.assertEqual(items[0], {
            "title": "A Light in the Attic",
            "price": "£51.77",
            "rating": "3"
        })
        self.assertEqual(items[1], {
            "title": "Tipping the Velvet",
            "price": "£53.74",
            "rating": "1"
        })

class TestScraperRouter(unittest.TestCase):
    def setUp(self):
        self.router = ScraperRouter()

    def test_route_books_to_scrape(self):
        engine = self.router.get_engine("https://books.toscrape.com/catalogue/category/books_1/index.html")
        self.assertIsInstance(engine, BooksToScrapeEngine)

    def test_route_external_domain(self):
        engine = self.router.get_engine("https://quotes.toscrape.com/")
        self.assertIsInstance(engine, GeminiEngine)

if __name__ == "__main__":
    unittest.main()
