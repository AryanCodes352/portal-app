import tempfile
import unittest
from pathlib import Path

from core.database import Database
from core.models import Course


class CourseAttendanceBoundsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Database(str(Path(directory.name) / "test.db"))

    def test_invalid_attendance_is_rejected(self):
        for value in (-15.0, -0.1, 100.1, 150.0, float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.db.upsert_course(Course("c1", "SE", attendance_pct=value))
                self.assertEqual(self.db.get_all_courses(), [])

    def test_rejected_update_keeps_the_stored_value(self):
        self.db.upsert_course(Course("c1", "SE", attendance_pct=80.0))
        with self.assertRaises(ValueError):
            self.db.upsert_course(Course("c1", "SE", attendance_pct=150.0))
        self.assertEqual(self.db.get_all_courses()[0].attendance_pct, 80.0)

    def test_valid_attendance_is_stored(self):
        for value in (0.0, 0, 74.9, 100, 100.0):
            with self.subTest(value=value):
                self.db.upsert_course(Course("c1", "SE", attendance_pct=value))
                self.assertEqual(self.db.get_all_courses()[0].attendance_pct, value)


if __name__ == "__main__":
    unittest.main()
