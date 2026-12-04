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

    def test_all_supported_types_capture_through_the_same_entry_point(self):
        cases = (
            ("A thought to keep", Entry.Kind.NOTE),
            ("Prepare for the exam", Entry.Kind.TASK),
            ("Remind me to bring my notes", Entry.Kind.REMINDER),
        )

        for body, expected_kind in cases:
            with self.subTest(body=body):
                response = self.client.post(
                    reverse("organizer:capture"), {"body": body}
                )
                self.assertRedirects(response, reverse("organizer:inbox"))
                entry = Entry.objects.get(body=body)
                self.assertEqual(entry.kind, expected_kind)

        inbox = self.client.get(reverse("organizer:inbox"))
        for body, _ in cases:
            self.assertContains(inbox, body)

    def test_blank_capture_is_rejected_without_partial_entry(self):
        response = self.client.post(reverse("organizer:capture"), {"body": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Entry.objects.exists())

    def test_correction_to_supported_kind_persists_after_reopening(self):
        captured = Entry.objects.create(
            body="Prepare for the exam",
            kind=Entry.Kind.TASK,
        )

        response = self.client.post(
            reverse("organizer:edit", args=[captured.pk]),
            {
                "body": captured.body,
                "kind": Entry.Kind.NOTE,
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "UTC",
            },
        )

        self.assertRedirects(response, reverse("organizer:inbox"))
        captured.refresh_from_db()
        self.assertEqual(captured.kind, Entry.Kind.NOTE)
        reopened = self.client.get(reverse("organizer:edit", args=[captured.pk]))
        self.assertContains(reopened, 'value="note" selected')
