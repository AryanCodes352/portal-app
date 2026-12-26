import unittest
from datetime import datetime
from unittest.mock import patch

from core.models import AcademicActivity, ActivityType, SubmissionStatus
from notifier.formatter import NotificationFormatter


class ActivityNotificationUrlTests(unittest.TestCase):
    def assert_optional_link(self, format_notification, label):
        activity = AcademicActivity("a1", "c1", "Example", ActivityType.ASSIGNMENT, "HW 1")
        for url in ("https://example.test/task", " https://example.test/task "):
            with self.subTest(url=url):
                activity.portal_url = url
                suffix = f"\n{label}{url}"
                linked_message = format_notification(activity)
                self.assertTrue(linked_message.endswith(suffix))

        for url in ("", " \t\n"):
            with self.subTest(url=url):
                activity.portal_url = url
                self.assertEqual(format_notification(activity), linked_message.removesuffix(suffix))

    def test_deadline_reminder_omits_blank_portal_url(self):
        self.assert_optional_link(
            lambda activity: NotificationFormatter.format_deadline_reminder(activity, 12),
            "🔗 *Portal Link:* ",
        )

    def test_status_changes_omit_blank_portal_url(self):
        with patch("notifier.formatter.datetime") as clock:
            clock.now.return_value = datetime(2026, 1, 15, 12)
            for status in (SubmissionStatus.SUBMITTED, SubmissionStatus.NOT_SUBMITTED):
                with self.subTest(status=status):
                    self.assert_optional_link(
                        lambda activity: NotificationFormatter.format_status_change(
                            activity, SubmissionStatus.UNKNOWN.value, status.value
                        ),
                        "🔗 ",
                    )
