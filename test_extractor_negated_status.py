import sys
import types

import pytest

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

ext = OdoCustExtractor("https://odoo.cust.edu.pk")


@pytest.mark.parametrize("text", [
    "Not Submitted", "Unsubmitted", "Not Completed", "Incomplete",
    "Not Uploaded", "Not Received", "Unreceived", "Not Checked",
    "Unchecked", "Not Evaluated", "Unevaluated", "  NOT   UPLOADED ",
])
def test_negated_is_not_submitted(text):
    assert ext._parse_submission_status(text) == SubmissionStatus.NOT_SUBMITTED


@pytest.mark.parametrize("text,expected", [
    ("Submitted", SubmissionStatus.SUBMITTED),
    ("Uploaded", SubmissionStatus.SUBMITTED),
    ("Late Submitted", SubmissionStatus.LATE_SUBMITTED),
    ("Graded", SubmissionStatus.GRADED),
    ("Checked", SubmissionStatus.GRADED),
    ("Evaluated", SubmissionStatus.GRADED),
])
def test_positive_still_works(text, expected):
    assert ext._parse_submission_status(text) == expected
