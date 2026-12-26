import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course


class MalformedReminderJsonTests(unittest.TestCase):
    INVALID_VALUES = ("corrupt-json", "{", "{}", "null", "42", '"text"', "", b"\xff")

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db_path = str(Path(directory.name) / "test.db")
        self.db = Database(self.db_path)
        self.db.upsert_course(Course(course_id="c1", name="CS"))
        self.db.upsert_activity(self._activity())

    def _activity(self):
        return AcademicActivity("a1", "c1", "CS", ActivityType.ASSIGNMENT, "HW1")

    def _set_reminders(self, value):
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                "UPDATE activities SET reminders_sent = ? WHERE activity_id = ?",
                (value, "a1"),
            )
            conn.commit()

    def test_read_invalid_reminders_as_empty_list(self):
        self.db.upsert_activity(
            AcademicActivity("a2", "c1", "CS", ActivityType.ASSIGNMENT, "HW2",
                             reminders_sent=[72])
        )
        for value in self.INVALID_VALUES:
            with self.subTest(value=value):
                self._set_reminders(value)
                self.assertEqual(self.db.get_activity("a1").reminders_sent, [])
                activities = {a.activity_id: a.reminders_sent for a in self.db.get_all_activities()}
                self.assertEqual(activities, {"a1": [], "a2": [72]})

    def test_upsert_recovers_from_invalid_reminders(self):
        for value in self.INVALID_VALUES:
            with self.subTest(value=value):
                self._set_reminders(value)
                activity = self._activity()
                activity.description = f"Updated: {value!r}"
                saved, is_new, _ = self.db.upsert_activity(activity)
                self.assertFalse(is_new)
                self.assertEqual(saved.reminders_sent, [])
                self.assertEqual(self.db.get_activity("a1").description, activity.description)

    def test_record_reminder_repairs_corrupt_value(self):
        for value in self.INVALID_VALUES:
            with self.subTest(value=value):
                self._set_reminders(value)
                self.db.record_reminder_sent("a1", 24)
                self.db.record_reminder_sent("a1", 24)
                with closing(sqlite3.connect(self.db_path)) as conn:
                    raw = conn.execute(
                        "SELECT reminders_sent FROM activities WHERE activity_id = ?",
                        ("a1",),
                    ).fetchone()[0]
                self.assertEqual(json.loads(raw), [24])

    def test_preserves_valid_history_and_avoids_duplicate_reminders(self):
        self._set_reminders("[72, 48]")
        self.assertEqual(self.db.get_activity("a1").reminders_sent, [72, 48])
        saved, _, _ = self.db.upsert_activity(self._activity())
        self.assertEqual(saved.reminders_sent, [72, 48])
        self.db.record_reminder_sent("a1", 48)
        self.db.record_reminder_sent("a1", 24)
        self.assertEqual(self.db.get_activity("a1").reminders_sent, [72, 48, 24])


if __name__ == "__main__":
    unittest.main()
