"""Offline regressions for malformed reminder intervals and history."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course, SubmissionStatus
from engine.deadline import DeadlineEngine


class InvalidReminderHistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Database(str(Path(directory.name) / "test.db"))
        self.db.upsert_course(Course(course_id="c1", name="Example"))
        self.activity = AcademicActivity(
            activity_id="a1", course_id="c1", course_name="Example",
            activity_type=ActivityType.ASSIGNMENT, title="Sample assignment",
            deadline=datetime.now() + timedelta(minutes=30),
            submission_status=SubmissionStatus.NOT_SUBMITTED,
        )

    def test_ignores_malformed_history_from_the_database(self):
        self.activity.reminders_sent = ["24", None, False, True]
        self.db.upsert_activity(self.activity)
        engine = DeadlineEngine(self.db, [24, 12, 1])

        due = engine.evaluate_reminders()

        self.assertEqual([(activity.activity_id, hours) for activity, hours in due], [("a1", 1)])

    def test_records_one_hour_reminder_even_with_true_in_the_history(self):
        self.activity.reminders_sent = [True, 12]
        self.db.upsert_activity(self.activity)
        engine = DeadlineEngine(self.db, [12, 1])

        self.assertEqual([hours for _, hours in engine.evaluate_reminders()], [1])
        self.db.record_reminder_sent("a1", 1)

        self.assertEqual(self.db.get_activity("a1").reminders_sent, [12, 1])
        self.assertEqual(engine.evaluate_reminders(), [])

    def test_engine_also_filters_history_from_in_memory_activities(self):
        self.activity.reminders_sent = ["1", None, True, 12]
        db = Mock()
        db.get_all_activities.return_value = [self.activity]

        self.assertEqual(DeadlineEngine(db, [12, 1]).evaluate_reminders(), [(self.activity, 1)])

    def test_boolean_thresholds_are_ignored_without_dropping_integer_one(self):
        self.assertEqual(DeadlineEngine(self.db, [True, False, 6]).reminder_hours, [6])
        intervals = DeadlineEngine(self.db, [True, 1]).reminder_hours
        self.assertEqual(intervals, [1])
        self.assertIs(type(intervals[0]), int)
