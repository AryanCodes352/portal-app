import sys
import types
import unittest

# Offline test: _parse_submission_status does not need BeautifulSoup.
# Stub bs4 only if it is not installed, so importing core.extractor works.
try:
    import bs4  # noqa: F401
except ImportError:
    _bs4_stub = types.ModuleType("bs4")

    class BeautifulSoup:  # minimal placeholder, never used by these tests
        def __init__(self, *args, **kwargs):
            raise RuntimeError("bs4 not installed")

    _bs4_stub.BeautifulSoup = BeautifulSoup
    sys.modules["bs4"] = _bs4_stub

from core.extractor import OdoCustExtractor  # noqa: E402
from core.models import SubmissionStatus  # noqa: E402


class ExtractorNegatedStatusTests(unittest.TestCase):
    def setUp(self):
        self.ext = OdoCustExtractor("https://odoo.cust.edu.pk")

    def test_negated_is_not_submitted(self):
        cases = [
            "Not Submitted", "Unsubmitted", "Not Completed", "Incomplete",
            "Not Uploaded", "Not Received", "Unreceived", "Not Checked",
            "Unchecked", "Not Evaluated", "Unevaluated", "  NOT   UPLOADED ",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(
                    self.ext._parse_submission_status(text),
                    SubmissionStatus.NOT_SUBMITTED,
                )

    def test_positive_still_works(self):
        cases = [
            ("Submitted", SubmissionStatus.SUBMITTED),
            ("Uploaded", SubmissionStatus.SUBMITTED),
            ("Late Submitted", SubmissionStatus.LATE_SUBMITTED),
            ("Graded", SubmissionStatus.GRADED),
            ("Checked", SubmissionStatus.GRADED),
            ("Evaluated", SubmissionStatus.GRADED),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.ext._parse_submission_status(text), expected)


if __name__ == "__main__":
    unittest.main()
