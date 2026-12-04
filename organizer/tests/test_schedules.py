from datetime import datetime, timedelta, timezone

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone as django_timezone

from organizer.forms import EntryEditForm
from organizer.models import Entry, ReminderSchedule
from organizer.services.reminders import reconcile_schedule


class ReminderScheduleTests(TestCase):
    def setUp(self):
        self.entry = Entry.objects.create(body="Dentist appointment", kind=Entry.Kind.REMINDER)
        self.now = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)

    def test_lead_bounds_accept_edges_and_reject_outside(self):
        appointment = self.now + timedelta(days=31)
        for lead in (300, 2_592_000):
            schedule = reconcile_schedule(self.entry, appointment, lead, now=self.now)
            self.assertEqual(schedule.lead_seconds, lead)
        for lead in (299, 2_592_001):
            with self.assertRaises(ValueError):
                reconcile_schedule(self.entry, appointment, lead, now=self.now)
        schedule.refresh_from_db()
        self.assertEqual(schedule.lead_seconds, 2_592_000)
        self.assertEqual(schedule.appointment_at, appointment)

    def test_repeat_is_idempotent_and_edit_rearms_same_row(self):
        appointment = self.now + timedelta(days=2)
        first = reconcile_schedule(self.entry, appointment, 900, now=self.now)
        self.assertEqual(first.send_at, appointment - timedelta(seconds=900))
        first.attempt_count = 2
        first.state = ReminderSchedule.State.ACCEPTED
        first.save()
        repeated = reconcile_schedule(self.entry, appointment, 900, now=self.now)
        self.assertEqual(first.pk, repeated.pk)
        self.assertEqual(repeated.state, ReminderSchedule.State.ACCEPTED)
        changed = reconcile_schedule(
            self.entry, appointment + timedelta(hours=1), 600, now=self.now
        )
        self.assertEqual(first.pk, changed.pk)
        self.assertEqual(changed.attempt_count, 0)
        self.assertEqual(changed.state, ReminderSchedule.State.PENDING)
        self.assertEqual(
            changed.send_at,
            appointment + timedelta(hours=1) - timedelta(seconds=600),
        )
        self.assertIsNone(changed.accepted_at)

    def test_past_send_time_is_missed(self):
        schedule = reconcile_schedule(
            self.entry, self.now + timedelta(minutes=5), 300, now=self.now
        )
        self.assertEqual(schedule.state, ReminderSchedule.State.MISSED)

    def test_changing_kind_cancels_pending_schedule(self):
        schedule = reconcile_schedule(
            self.entry, self.now + timedelta(days=1), 300, now=self.now
        )
        self.entry.kind = Entry.Kind.NOTE
        self.entry.save()
        reconcile_schedule(self.entry)
        schedule.refresh_from_db()
        self.assertEqual(schedule.state, ReminderSchedule.State.CANCELLED)

    def test_deleting_entry_removes_its_pending_schedule(self):
        reconcile_schedule(
            self.entry, self.now + timedelta(days=1), 300, now=self.now
        )
        self.entry.delete()
        self.assertFalse(ReminderSchedule.objects.exists())

    def test_reselecting_reminder_rearms_cancelled_schedule(self):
        appointment = self.now + timedelta(days=1)
        schedule = reconcile_schedule(self.entry, appointment, 300, now=self.now)
        self.entry.kind = Entry.Kind.NOTE
        self.entry.save()
        reconcile_schedule(self.entry)
        self.entry.kind = Entry.Kind.REMINDER
        self.entry.save()
        rearmed = reconcile_schedule(self.entry, appointment, 300, now=self.now)
        self.assertEqual(schedule.pk, rearmed.pk)
        self.assertEqual(rearmed.state, ReminderSchedule.State.PENDING)

    def test_edit_page_stores_browser_local_wall_time_as_utc(self):
        appointment = datetime(2026, 12, 5, 15, 30, tzinfo=timezone.utc)
        data = {
            "body": "Doctor",
            "kind": Entry.Kind.REMINDER,
            "appointment_local": "2026-12-05T10:30",
            "lead_minutes": "15",
            "timezone_name": "America/New_York",
        }
        form = EntryEditForm(data, instance=self.entry)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["appointment_at"], appointment)

    def test_invalid_lead_and_nonexistent_local_time_are_rejected(self):
        data = {
            "body": "Doctor",
            "kind": Entry.Kind.REMINDER,
            "appointment_local": "2026-03-08T02:30",
            "lead_minutes": "4",
            "timezone_name": "America/New_York",
        }
        form = EntryEditForm(data, instance=self.entry)
        self.assertFalse(form.is_valid())
        self.assertIn("lead_minutes", form.errors)
        self.assertIn("appointment_local", form.errors)

    def test_view_updates_one_schedule_and_removing_reminder_cancels(self):
        self.client.post(
            reverse("organizer:edit", args=[self.entry.pk]),
            {
                "body": self.entry.body,
                "kind": Entry.Kind.REMINDER,
                "appointment_local": "2026-12-10T10:00",
                "lead_minutes": "15",
                "timezone_name": "UTC",
            },
        )
        self.assertEqual(ReminderSchedule.objects.count(), 1)
        self.client.post(
            reverse("organizer:edit", args=[self.entry.pk]),
            {
                "body": self.entry.body,
                "kind": Entry.Kind.TASK,
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "UTC",
            },
        )
        self.assertEqual(ReminderSchedule.objects.count(), 1)
        self.assertEqual(
            ReminderSchedule.objects.get().state, ReminderSchedule.State.CANCELLED
        )

    def test_correcting_reminder_hides_appointment_from_inbox(self):
        schedule = reconcile_schedule(
            self.entry,
            django_timezone.now() + timedelta(hours=1),
            15 * 60,
        )
        schedule.state = ReminderSchedule.State.ACCEPTED
        schedule.save(update_fields=["state"])

        self.client.post(
            reverse("organizer:edit", args=[self.entry.pk]),
            {
                "body": self.entry.body,
                "kind": Entry.Kind.NOTE,
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "UTC",
            },
        )

        inbox = self.client.get(reverse("organizer:inbox"))
        self.assertNotContains(inbox, "Appointment:")

    def test_edit_page_renders_local_time_controls(self):
        schedule = reconcile_schedule(
            self.entry,
            self.now + timedelta(days=1),
            300,
            now=self.now,
        )
        response = self.client.get(reverse("organizer:edit", args=[self.entry.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'type="datetime-local"')
        self.assertContains(response, 'src="/static/organizer/app.js"')
        self.assertContains(response, schedule.appointment_at.isoformat())
