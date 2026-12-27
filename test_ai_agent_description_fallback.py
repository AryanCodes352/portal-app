import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.models import AcademicActivity, ActivityType
from engine.ai_agent import AcademicAIAgent


class DescriptionFallbackTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.agent = AcademicAIAgent(api_key="")
        self.activity = AcademicActivity(
            "synthetic-1", "example-course", "Example", ActivityType.ASSIGNMENT, "Lab"
        )
        self.activity.description = "Develop a REST service and submit a PDF report before Friday."
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.attachment = Path(self.tempdir.name) / "assignment.txt"
        self.activity.local_file_path = str(self.attachment)

    def test_empty_attachment_uses_description(self):
        self.attachment.write_text("", encoding="utf-8")
        result = self.agent.analyze_document_and_summarize(self.activity)
        self.assertIn(self.activity.description, result)

    def test_short_attachment_uses_description(self):
        self.attachment.write_text("  scanned  ", encoding="utf-8")
        result = self.agent.analyze_document_and_summarize(self.activity)
        self.assertIn(self.activity.description, result)

    def test_meaningful_attachment_takes_precedence(self):
        content = "Implement a calculator and submit the report."
        self.attachment.write_text(content, encoding="utf-8")
        result = self.agent.analyze_document_and_summarize(self.activity)
        self.assertIn(content, result)
        self.assertNotIn(self.activity.description, result)

    def test_no_meaningful_text_keeps_existing_message(self):
        self.activity.description = " See file "
        self.attachment.write_text("", encoding="utf-8")
        result = self.agent.analyze_document_and_summarize(self.activity)
        self.assertIn("Contents could not be textually extracted", result)

    def test_missing_attachment_keeps_description_fallback(self):
        result = self.agent.analyze_document_and_summarize(self.activity)
        self.assertIn(self.activity.description, result)


if __name__ == "__main__":
    unittest.main()
