import os
import unittest
from unittest import mock

from engine.rubric_auditor import RubricAuditor


def make_auditor():
    env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
    with mock.patch.dict(os.environ, env, clear=True):
        return RubricAuditor(api_key='')


def build_raw(missing_lines, fmt_lines):
    return (
        "COVERAGE_SCORE: 70\n\n"
        "MISSING_ITEMS:\n" + "\n".join(missing_lines) + "\n\n"
        "FORMATTING_ISSUES:\n" + "\n".join(fmt_lines) + "\n\n"
        "QUICK_SUMMARY:\nSynthetic summary."
    )


class ParseGeminiBulletTests(unittest.TestCase):
    def setUp(self):
        self.auditor = make_auditor()

    def parse(self, missing_lines, fmt_lines):
        return self.auditor._parse_gemini_response(build_raw(missing_lines, fmt_lines), "draft.txt")

    def test_star_none_is_placeholder(self):
        r = self.parse(["* None"], ["* None"])
        self.assertEqual(r["missing_items"], [])
        self.assertEqual(r["formatting_issues"], [])

    def test_unicode_bullet_no_issues_found_is_placeholder(self):
        r = self.parse(["• No issues found"], ["• No issues found"])
        self.assertEqual(r["missing_items"], [])
        self.assertEqual(r["formatting_issues"], [])

    def test_numbered_placeholders(self):
        r = self.parse(["1. None"], ["2) No issues found."])
        self.assertEqual(r["missing_items"], [])
        self.assertEqual(r["formatting_issues"], [])

    def test_real_items_have_clean_text(self):
        r = self.parse(
            ["* Add references", "• Explain methodology", "1. Include results table", "- Conclusion"],
            ["2) Use APA style", "* Missing title page"],
        )
        self.assertEqual(r["missing_items"], ["Add references", "Explain methodology", "Include results table", "Conclusion"])
        self.assertEqual(r["formatting_issues"], ["Use APA style", "Missing title page"])
        self.assertEqual(r["audit_result"], "Synthetic summary.")


if __name__ == "__main__":
    unittest.main()
