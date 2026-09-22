import json
import unittest
from scraper.formatters import format_items

class TestFormatters(unittest.TestCase):
    def setUp(self):
        self.sample_items = [
            {"title": "Book A", "price": "£10.00", "rating": "5"},
            {"title": "Book B", "price": "£15.50", "rating": "3"}
        ]

    def test_format_json(self):
        result = format_items(self.sample_items, "json")
        parsed = json.loads(result)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["title"], "Book A")
        self.assertEqual(parsed[1]["price"], "£15.50")

    def test_format_csv_standard(self):
        result = format_items(self.sample_items, "csv")
        lines = result.strip().split("\n")
        self.assertEqual(lines[0], "title,price,rating")
        self.assertEqual(lines[1], "Book A,£10.00,5")
        self.assertEqual(lines[2], "Book B,£15.50,3")

    def test_format_csv_with_lists_and_extra_fields(self):
        custom_items = [
            {"title": "Quote 1", "author": "Einstein", "tags": ["physics", "relativity"]},
            {"title": "Quote 2", "author": "Feynman", "tags": ["quantum"]}
        ]
        result = format_items(custom_items, "csv")
        lines = result.strip().split("\n")
        self.assertEqual(lines[0], "title,author,tags")
        self.assertEqual(lines[1], "Quote 1,Einstein,physics; relativity")
        self.assertEqual(lines[2], "Quote 2,Feynman,quantum")

    def test_format_csv_empty(self):
        result = format_items([], "csv")
        self.assertEqual(result, "")

    def test_invalid_format(self):
        with self.assertRaises(ValueError):
            format_items(self.sample_items, "xml")

if __name__ == "__main__":
    unittest.main()
