import unittest

from engine.rubric_auditor import RubricAuditor


class RubricTelegramAlertNoneFieldsTests(unittest.TestCase):
    def test_none_fields(self):
        audit = {
            "draft_file": None,
            "coverage_score": None,
            "missing_items": None,
            "formatting_issues": None,
            "audit_result": None,
        }
        alert = RubricAuditor.format_telegram_alert(audit)
        self.assertTrue(alert.startswith("🔴"))
        self.assertIn("📄 File: `Unknown`", alert)
        self.assertIn("Coverage Score: *0/100*", alert)
        self.assertNotIn("Missing Items", alert)
        self.assertNotIn("Formatting Issues", alert)
        self.assertNotIn("💬", alert)

    def test_nonnumeric_and_nonfinite_scores_default_to_zero(self):
        for score in ("bad", "85", [], {}, True, float("nan"), float("inf"), -float("inf")):
            with self.subTest(score=score):
                alert = RubricAuditor.format_telegram_alert({"coverage_score": score})
                self.assertTrue(alert.startswith("🔴"))
                self.assertIn("Coverage Score: *0/100*", alert)

    def test_blank_draft_file(self):
        for filename in (None, "", "   \t"):
            with self.subTest(filename=filename):
                alert = RubricAuditor.format_telegram_alert({"draft_file": filename})
                self.assertIn("📄 File: `Unknown`", alert)

    def test_missing_fields(self):
        alert = RubricAuditor.format_telegram_alert({})
        self.assertTrue(alert.startswith("🔴"))
        self.assertIn("📄 File: `Unknown`", alert)
        self.assertIn("Coverage Score: *0/100*", alert)
        self.assertNotIn("💬", alert)

    def test_valid_scores_and_existing_markdown_format(self):
        for score, emoji in ((0, "🔴"), (49.5, "🔴"), (50, "🟡"), (79.5, "🟡"), (80, "🟢"), (100, "🟢")):
            with self.subTest(score=score):
                audit = {
                    "draft_file": "report_v1.txt",
                    "coverage_score": score,
                    "missing_items": ["Missing *methodology*"] + ["other"] * 4 + ["not displayed"],
                    "formatting_issues": ["Check `heading`", "issue 2", "issue 3", "not displayed"],
                    "audit_result": "Needs_work",
                }
                alert = RubricAuditor.format_telegram_alert(audit)
                self.assertTrue(alert.startswith(emoji))
                self.assertIn(f"Coverage Score: *{score}/100*", alert)
                self.assertIn(r"report\_v1.txt", alert)
                self.assertIn(r"Missing \*methodology\*", alert)
                self.assertIn(r"Check \`heading\`", alert)
                self.assertIn(r"Needs\_work", alert)
                self.assertNotIn("not displayed", alert)
