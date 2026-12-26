import unittest

from engine.gpa_engine import GPAEngine


class StrategicAdvisingTests(unittest.TestCase):
    def test_attendance_thresholds(self):
        for value, level in [("72.5", "CRITICAL"), (74.9, "CRITICAL"),
                             (75, "WARNING"), ("79.9", "WARNING")]:
            with self.subTest(value=value):
                advice = GPAEngine.get_strategic_advising([{"attendance_pct": value}])
                self.assertEqual(len(advice), 1)
                self.assertIn(level, advice[0])
                self.assertIn(f"{float(value):.1f}%", advice[0])

    def test_no_warning_for_unknown_or_sufficient_attendance(self):
        for value in [None, "", "N/A", 80, "95"]:
            with self.subTest(value=value):
                self.assertEqual(GPAEngine.get_strategic_advising([{"attendance_pct": value}]), [])

    def test_missing_attendance_keeps_fyp_advice(self):
        for course in [{"is_fyp": True}, {"is_fyp": True, "attendance_pct": None}]:
            advice = GPAEngine.get_strategic_advising([course])
            self.assertEqual(len(advice), 1)
            self.assertIn("FYP", advice[0])
