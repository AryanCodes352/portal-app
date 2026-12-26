"""Offline regression: LATE_SUBMITTED counts as completed in the daily summary."""
import importlib
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch


def _stub_if_missing(name, **attrs):
    """Offline runs: stub third-party modules that are not installed."""
    try:
        importlib.import_module(name)
    except ImportError:
        mod = MagicMock(name=name)
        for key, value in attrs.items():
            setattr(mod, key, value)
        sys.modules[name] = mod


_stub_if_missing("dotenv", load_dotenv=lambda *a, **k: False)
_stub_if_missing("requests")
_stub_if_missing("urllib3")
_stub_if_missing("bs4")
try:  # playwright is only needed for live login
    import playwright.sync_api  # noqa: F401
except ImportError:
    _pw = types.ModuleType("playwright")
    _sync = types.ModuleType("playwright.sync_api")
    _sync.sync_playwright = Mock()
    _pw.sync_api = _sync
    sys.modules["playwright"] = _pw
    sys.modules["playwright.sync_api"] = _sync

import config  # noqa: E402
from core.database import Database  # noqa: E402
from core.models import AcademicActivity, ActivityType, SubmissionStatus  # noqa: E402
from engine.monitor import AcademicMonitorAgent  # noqa: E402


class DailySummaryLateSubmittedTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db = Database(str(Path(self.temp_dir.name) / "test.db"))
        self.db.set_setting("daily_summary_enabled", "true")
        self.db.set_setting("daily_summary_time", "00:00")
        self.notifier = Mock()
        self.notifier.send_message.return_value = True
        with patch.object(config, "REMINDER_HOURS", []), \
             patch("engine.monitor.DocumentDownloader"), \
             patch("engine.monitor.AcademicAIAgent"):
            self.monitor = AcademicMonitorAgent(Mock(), self.db, Mock(), self.notifier)

    def activity(self, activity_id, status):
        return AcademicActivity(
            activity_id, "c1", "Example Course", ActivityType.ASSIGNMENT, activity_id,
            deadline=datetime.now() + timedelta(hours=10), submission_status=status,
        )

    def test_late_submitted_is_completed(self):
        items = [self.activity("late", SubmissionStatus.LATE_SUBMITTED),
                 self.activity("done", SubmissionStatus.SUBMITTED),
                 self.activity("graded", SubmissionStatus.GRADED),
                 self.activity("open", SubmissionStatus.NOT_SUBMITTED)]
        with patch.object(self.db, "get_all_activities", return_value=items), \
             patch("engine.monitor.time.sleep"), \
             patch("engine.monitor.NotificationFormatter.format_daily_summary",
                   return_value="summary") as fmt:
            self.monitor._check_daily_summary([])
        fmt.assert_called_once()
        kw = fmt.call_args.kwargs
        ids = lambda key: {a.activity_id for a in kw[key]}
        self.assertEqual(ids("upcoming_items"), {"open"})
        self.assertEqual(ids("unsubmitted_items"), {"open"})
        self.assertEqual(ids("submitted_items"), {"late", "done", "graded"})


if __name__ == "__main__":
    unittest.main()
