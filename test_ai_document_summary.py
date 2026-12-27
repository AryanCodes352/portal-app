import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from core.models import AcademicActivity, ActivityType
from engine.ai_agent import AcademicAIAgent


class DocumentSummaryTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.agent = AcademicAIAgent(api_key="")
        self.activity = AcademicActivity(
            "synthetic-1", "example-course", "Example", ActivityType.ASSIGNMENT, "Assignment"
        )

    def test_single_line_can_cover_all_three_categories(self):
        sentence = "Develop a REST API and submit a PDF report before the strict deadline for 10 marks."
        self.activity.description = sentence
        result = self.agent.analyze_document_and_summarize(self.activity)
        self.assertEqual(result, f"📌 Task / 📦 Deliverable / ⚠️ Note: {sentence}")
        self.assertEqual(result.count(sentence), 1)

    def test_multiple_lines_preserve_distinct_requirements(self):
        task = "Implement a small calculator."
        deliverable = "Submit the PDF report."
        note = "Late work incurs a penalty."
        self.activity.description = "\n".join((task, deliverable, note))
        self.assertEqual(
            self.agent.analyze_document_and_summarize(self.activity),
            f"📌 Task: {task}\n📦 Deliverable: {deliverable}\n⚠️ Note: {note}",
        )

    def test_shared_task_and_deliverable_have_separate_note(self):
        sentence = "Implement a calculator and submit the report."
        note = "Late work incurs a penalty."
        with tempfile.TemporaryDirectory() as directory:
            draft = Path(directory) / "synthetic.txt"
            draft.write_text("\n".join((sentence, sentence, note)), encoding="utf-8")
            result = self.agent.analyze_document_and_summarize(self.activity, str(draft))
        self.assertEqual(result, f"📌 Task / 📦 Deliverable: {sentence}\n⚠️ Note: {note}")
        self.assertEqual(result.count(sentence), 1)

    def test_deadline_fallback_is_preserved(self):
        sentence = "Implement a small calculator and submit the PDF."
        self.activity.description = sentence
        self.activity.deadline = datetime(2027, 1, 2, 14, 0)
        self.assertEqual(
            self.agent.analyze_document_and_summarize(self.activity),
            f"📌 Task / 📦 Deliverable: {sentence}\n⏰ Due: Jan 02, 02:00 PM",
        )


if __name__ == "__main__":
    unittest.main()
