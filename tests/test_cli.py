import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from scraper.cli import main, prompt_input

class TestCLI(unittest.TestCase):

    @patch("sys.stdin.readline", return_value="test input\n")
    @patch("sys.stderr.write")
    @patch("sys.stderr.flush")
    def test_prompt_input(self, mock_flush, mock_write, mock_readline):
        result = prompt_input("Test prompt: ")
        self.assertEqual(result, "test input")
        mock_write.assert_called_once_with("Test prompt: ")
        mock_flush.assert_called_once()

    @patch("sys.stdin.readline", return_value="")
    @patch("sys.stderr.write")
    @patch("sys.stderr.flush")
    def test_prompt_input_eof(self, mock_flush, mock_write, mock_readline):
        with self.assertRaises(EOFError):
            prompt_input("Test prompt: ")

    @patch("scraper.cli.prompt_input")
    @patch("scraper.cli.WebCrawler")
    @patch("scraper.cli.print")
    def test_main_default_run(self, mock_print, mock_crawler_cls, mock_prompt):
        # Empty inputs should use defaults: url="https://books.toscrape.com/", depth=0
        mock_prompt.side_effect = ["", ""]
        mock_crawler_instance = MagicMock()
        mock_crawler_instance.crawl.return_value = [{"title": "Book 1", "price": "£10.00", "rating": "5"}]
        mock_crawler_cls.return_value = mock_crawler_instance

        main([])

        mock_crawler_instance.crawl.assert_called_once_with(
            "https://books.toscrape.com/",
            max_depth=0
        )
        mock_print.assert_called_once()
        printed_arg = mock_print.call_args[0][0]
        parsed = json.loads(printed_arg)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["title"], "Book 1")

    @patch("scraper.cli.prompt_input")
    @patch("scraper.cli.WebCrawler")
    @patch("scraper.cli.print")
    def test_main_interactive_custom(self, mock_print, mock_crawler_cls, mock_prompt):
        mock_prompt.side_effect = ["https://books.toscrape.com/catalogue/page-2.html", "2"]
        mock_crawler_instance = MagicMock()
        mock_crawler_instance.crawl.return_value = []
        mock_crawler_cls.return_value = mock_crawler_instance

        main([])

        mock_crawler_instance.crawl.assert_called_once_with(
            "https://books.toscrape.com/catalogue/page-2.html",
            max_depth=2
        )

    @patch("scraper.cli.WebCrawler")
    @patch("scraper.cli.print")
    def test_main_non_interactive_flags(self, mock_print, mock_crawler_cls):
        mock_crawler_instance = MagicMock()
        mock_crawler_instance.crawl.return_value = [{"title": "Book NonInteractive", "price": "£20.00", "rating": "4"}]
        mock_crawler_cls.return_value = mock_crawler_instance

        main(["--url", "https://books.toscrape.com/page-3.html", "--depth", "1", "--format", "json"])

        mock_crawler_instance.crawl.assert_called_once_with(
            "https://books.toscrape.com/page-3.html",
            max_depth=1
        )
        mock_print.assert_called_once()
        parsed = json.loads(mock_print.call_args[0][0])
        self.assertEqual(parsed[0]["title"], "Book NonInteractive")

    @patch("scraper.cli.WebCrawler")
    def test_main_csv_output_file(self, mock_crawler_cls):
        mock_crawler_instance = MagicMock()
        mock_crawler_instance.crawl.return_value = [
            {"title": "Book CSV", "price": "£12.34", "rating": "2"}
        ]
        mock_crawler_cls.return_value = mock_crawler_instance

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "output.csv")
            main(["--url", "https://books.toscrape.com/", "--format", "csv", "--output", out_file])

            self.assertTrue(os.path.exists(out_file))
            with open(out_file, "r", encoding="utf-8") as f:
                content = f.read()

            lines = content.strip().split("\n")
            self.assertEqual(lines[0], "title,price,rating")
            self.assertEqual(lines[1], "Book CSV,£12.34,2")

if __name__ == "__main__":
    unittest.main()
