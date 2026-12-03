from django.test import TestCase
from django.urls import reverse

from organizer.models import Entry, ReminderSchedule
from organizer.services.classification import suggest_kind


class ClassificationTests(TestCase):
    def test_reminder_cues_precede_task_cues(self):
        self.assertEqual(suggest_kind("Call Sam; remind me tomorrow"), Entry.Kind.REMINDER)
        self.assertEqual(suggest_kind("REMINDER: pay rent"), Entry.Kind.REMINDER)
        self.assertEqual(suggest_kind("Don't let me forget the call"), Entry.Kind.REMINDER)

    def test_task_markers_and_leading_verbs(self):
        self.assertEqual(suggest_kind("TODO: email professor"), Entry.Kind.TASK)
        self.assertEqual(suggest_kind("[ ] study chapter four"), Entry.Kind.TASK)
        self.assertEqual(suggest_kind("Prepare for the exam"), Entry.Kind.TASK)

    def test_ambiguous_text_and_date_only_are_notes(self):
        self.assertEqual(suggest_kind("Dentist appointment Friday"), Entry.Kind.NOTE)
        self.assertEqual(suggest_kind("A thought to keep"), Entry.Kind.NOTE)


class CaptureViewTests(TestCase):
    def test_inbox_today_and_notification_settings_render(self):
        for route in (
            reverse("organizer:today"),
            reverse("organizer:inbox"),
            reverse("organizer:notification-settings"),
        ):
            self.assertEqual(self.client.get(route).status_code, 200)

    def test_capture_saves_suggestion_without_creating_schedule(self):
        response = self.client.post(
            reverse("organizer:capture"), {"body": "Remind me to bring my notes"}
        )
        self.assertRedirects(response, reverse("organizer:inbox"))
        entry = Entry.objects.get()
        self.assertEqual(entry.kind, Entry.Kind.REMINDER)
        self.assertFalse(ReminderSchedule.objects.exists())
        inbox = self.client.get(reverse("organizer:inbox"))
        self.assertContains(inbox, "Remind me to bring my notes")

    def test_blank_capture_is_rejected_without_partial_entry(self):
        response = self.client.post(reverse("organizer:capture"), {"body": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Entry.objects.exists())
