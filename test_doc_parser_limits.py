import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.doc_parser import DocumentParser


class DocumentLimitTests(unittest.TestCase):
    def test_text_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "notes.txt"
            path.write_text("Hello World", encoding="utf-8")
            for limit, expected in [(-5, ""), (0, ""), (5, "Hello")]:
                with self.subTest(limit=limit):
                    self.assertEqual(DocumentParser.extract_text(str(path), limit), expected)

    def test_empty_budget_skips_archive_processing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "notes.zip"
            path.touch()
            with patch.object(DocumentParser, "_extract_from_zip") as extract:
                self.assertEqual(DocumentParser.extract_text(str(path), 0), "")
                extract.assert_not_called()
