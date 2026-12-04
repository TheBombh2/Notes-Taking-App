from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone as django_timezone

from organizer.forms import EntryEditForm
from organizer.models import Entry, ReminderSchedule
from organizer.services.reminders import reconcile_schedule
from organizer.queries import today_entries, upcoming_entries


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

    def test_task_due_time_accepts_blank_and_device_local_value(self):
        blank = EntryEditForm(
            {
                "body": "Study",
                "kind": Entry.Kind.TASK,
                "due_local": "",
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "UTC",
            },
            instance=Entry.objects.create(body="Study", kind=Entry.Kind.TASK),
        )
        self.assertTrue(blank.is_valid(), blank.errors)
        self.assertIsNone(blank.cleaned_data["due_at"])

        supplied = EntryEditForm(
            {
                "body": "Study",
                "kind": Entry.Kind.TASK,
                "due_local": "2026-12-05T10:30",
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "America/New_York",
            },
            instance=Entry.objects.create(body="Study", kind=Entry.Kind.TASK),
        )
        self.assertTrue(supplied.is_valid(), supplied.errors)
        self.assertEqual(
            supplied.cleaned_data["due_at"],
            datetime(2026, 12, 5, 15, 30, tzinfo=timezone.utc),
        )

    def test_invalid_device_local_task_time_is_rejected(self):
        form = EntryEditForm(
            {
                "body": "Study",
                "kind": Entry.Kind.TASK,
                "due_local": "2026-03-08T02:30",
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "America/New_York",
            },
            instance=Entry.objects.create(body="Study", kind=Entry.Kind.TASK),
        )
        self.assertFalse(form.is_valid())
        self.assertIn("due_local", form.errors)

    def test_today_and_upcoming_split_by_device_local_calendar(self):
        now = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)
        undated = Entry.objects.create(body="Undated", kind=Entry.Kind.TASK)
        overdue = Entry.objects.create(
            body="Overdue",
            kind=Entry.Kind.TASK,
            due_at=datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc),
        )
        today_task = Entry.objects.create(
            body="Today",
            kind=Entry.Kind.TASK,
            due_at=datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc),
        )
        future_task = Entry.objects.create(
            body="Future",
            kind=Entry.Kind.TASK,
            due_at=datetime(2026, 12, 6, 15, 0, tzinfo=timezone.utc),
        )
        completed = Entry.objects.create(
            body="Done",
            kind=Entry.Kind.TASK,
            due_at=datetime(2026, 12, 4, 16, 0, tzinfo=timezone.utc),
            completed_at=now,
        )
        note = Entry.objects.create(body="A note", kind=Entry.Kind.NOTE)

        today_reminder = Entry.objects.create(
            body="Today reminder", kind=Entry.Kind.REMINDER
        )
        reconcile_schedule(
            today_reminder,
            datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc),
            900,
            now=now,
        )
        future_reminder = Entry.objects.create(
            body="Future reminder", kind=Entry.Kind.REMINDER
        )
        reconcile_schedule(
            future_reminder,
            datetime(2026, 12, 6, 15, 0, tzinfo=timezone.utc),
            900,
            now=now,
        )

        today = set(today_entries(now, "America/New_York").values_list("pk", flat=True))
        upcoming = set(upcoming_entries(now, "America/New_York").values_list("pk", flat=True))
        self.assertTrue({undated.pk, overdue.pk, today_task.pk, today_reminder.pk}.issubset(today))
        self.assertIn(future_task.pk, upcoming)
        self.assertIn(future_reminder.pk, upcoming)
        self.assertNotIn(completed.pk, today)
        self.assertNotIn(completed.pk, upcoming)
        self.assertNotIn(note.pk, today)
        self.assertNotIn(note.pk, upcoming)

    def test_completion_persists_and_omits_task_from_active_views(self):
        task = Entry.objects.create(body="Finish", kind=Entry.Kind.TASK)
        response = self.client.post(
            reverse("organizer:complete", args=[task.pk]),
        )
        self.assertRedirects(response, reverse("organizer:today"))
        task.refresh_from_db()
        self.assertIsNotNone(task.completed_at)
        today = self.client.get(
            reverse("organizer:today"),
            HTTP_COOKIE="device_timezone=UTC",
        )
        self.assertNotContains(today, "Finish")

    @patch("organizer.views.timezone.now")
    def test_missed_today_reminder_remains_visible_and_encoded_timezone_is_decoded(self, mocked_now):
        now = datetime(2026, 12, 5, 2, 30, tzinfo=timezone.utc)
        mocked_now.return_value = now
        reminder = Entry.objects.create(
            body="Missed local today reminder",
            kind=Entry.Kind.REMINDER,
        )
        reconcile_schedule(
            reminder,
            datetime(2026, 12, 5, 2, 30, tzinfo=timezone.utc),
            900,
            now=now,
        )
        reminder.reminder_schedule.state = ReminderSchedule.State.MISSED
        reminder.reminder_schedule.save(update_fields=["state"])

        response = self.client.get(
            reverse("organizer:today"),
            HTTP_COOKIE="device_timezone=Etc%2FGMT%2B5",
        )
        today = set(response.context["today_entries"].values_list("pk", flat=True))
        upcoming = set(response.context["upcoming_entries"].values_list("pk", flat=True))
        self.assertIn(reminder.pk, today)
        self.assertNotIn(reminder.pk, upcoming)
