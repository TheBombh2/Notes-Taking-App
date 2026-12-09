from datetime import datetime, timedelta, timezone as datetime_timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.db import DatabaseError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from organizer.models import Entry, OrganizerList, ReminderSchedule, Tag


TAG_SLUGS = {
    "exam", "due-today", "deadline", "office-hours", "study-group", "registration",
    "tuition", "presentation", "lab", "advisor", "campus-event", "library-return",
    "follow-up", "weekly-review", "admin", "homework", "reading", "essay", "research",
    "group-project", "revision", "practice-test", "coding", "lab-report", "urgent",
    "quick-win", "in-progress", "waiting-on", "extra-credit", "submit", "lecture",
    "summary", "formulas", "definitions", "exam-prep", "syllabus", "case-study",
    "quotes", "diagrams", "q-and-a", "book-notes", "project-ideas", "cheatsheet",
    "feedback", "resources",
}


class OrganizationModelTests(TestCase):
    def test_migration_seeds_the_complete_fixed_catalog(self):
        self.assertSetEqual(set(Tag.objects.values_list("slug", flat=True)), TAG_SLUGS)
        self.assertEqual(Tag.objects.get(slug="q-and-a").name, "Q&A")
        self.assertSetEqual(
            set(Tag.objects.values_list("scope", flat=True)),
            {Tag.Scope.PREDEFINED},
        )

    def test_entry_can_have_many_tags_and_only_one_list(self):
        entry = Entry.objects.create(body="Prepare for exam", kind=Entry.Kind.TASK)
        first_list = OrganizerList.objects.create(name="Study")
        second_list = OrganizerList.objects.create(name="Research")
        entry.tags.set([Tag.objects.get(slug="exam"), Tag.objects.get(slug="deadline")])
        entry.organizer_list = first_list
        entry.save()

        entry.organizer_list = second_list
        entry.save()
        entry.refresh_from_db()

        self.assertSetEqual(
            set(entry.tags.values_list("slug", flat=True)), {"exam", "deadline"}
        )
        self.assertEqual(entry.organizer_list, second_list)
        self.assertEqual(OrganizerList.objects.count(), 2)


class OrganizationViewTests(TestCase):
    def setUp(self):
        self.exam = Tag.objects.get(slug="exam")
        self.deadline = Tag.objects.get(slug="deadline")
        self.urgent = Tag.objects.get(slug="urgent")

    def test_edit_assigns_and_clears_tags_and_list_without_changing_schedule(self):
        organizer_list = OrganizerList.objects.create(name="Study")
        another_list = OrganizerList.objects.create(name="Projects")
        entry = Entry.objects.create(
            body="Meet the advisor",
            kind=Entry.Kind.REMINDER,
        )
        appointment = (timezone.now() + timedelta(days=2)).replace(second=0, microsecond=0)
        schedule = ReminderSchedule.objects.create(
            entry=entry,
            appointment_at=appointment,
            lead_seconds=900,
            send_at=appointment - timedelta(minutes=15),
            state=ReminderSchedule.State.ACCEPTED,
            attempt_count=2,
            accepted_at=timezone.now(),
        )
        local_appointment = timezone.localtime(appointment, ZoneInfo("UTC")).strftime(
            "%Y-%m-%dT%H:%M"
        )

        response = self.client.post(
            reverse("organizer:edit", args=[entry.pk]),
            {
                "body": entry.body,
                "kind": Entry.Kind.REMINDER,
                "tags": [self.exam.pk, self.urgent.pk],
                "organizer_list": organizer_list.pk,
                "due_local": "",
                "appointment_local": local_appointment,
                "lead_minutes": "15",
                "timezone_name": "UTC",
            },
        )
        self.assertRedirects(response, reverse("organizer:inbox"))
        entry.refresh_from_db()
        schedule.refresh_from_db()
        self.assertSetEqual(
            set(entry.tags.values_list("pk", flat=True)), {self.exam.pk, self.urgent.pk}
        )
        self.assertEqual(entry.organizer_list, organizer_list)
        self.assertEqual(entry.kind, Entry.Kind.REMINDER)
        self.assertEqual(schedule.appointment_at, appointment)
        self.assertEqual(schedule.lead_seconds, 900)
        self.assertEqual(schedule.state, ReminderSchedule.State.ACCEPTED)
        self.assertEqual(schedule.attempt_count, 2)

        response = self.client.post(
            reverse("organizer:edit", args=[entry.pk]),
            {
                "body": entry.body,
                "kind": Entry.Kind.REMINDER,
                "tags": [],
                "organizer_list": "",
                "due_local": "",
                "appointment_local": local_appointment,
                "lead_minutes": "15",
                "timezone_name": "UTC",
            },
        )
        self.assertRedirects(response, reverse("organizer:inbox"))
        entry.refresh_from_db()
        schedule.refresh_from_db()
        self.assertFalse(entry.tags.exists())
        self.assertIsNone(entry.organizer_list)
        self.assertEqual(entry.kind, Entry.Kind.REMINDER)
        self.assertEqual(schedule.appointment_at, appointment)
        self.assertEqual(schedule.state, ReminderSchedule.State.ACCEPTED)
        self.assertEqual(schedule.attempt_count, 2)

        response = self.client.post(
            reverse("organizer:edit", args=[entry.pk]),
            {
                "body": entry.body,
                "kind": Entry.Kind.REMINDER,
                "tags": [],
                "organizer_list": another_list.pk,
                "due_local": "",
                "appointment_local": local_appointment,
                "lead_minutes": "15",
                "timezone_name": "UTC",
            },
        )
        self.assertRedirects(response, reverse("organizer:inbox"))
        entry.refresh_from_db()
        self.assertEqual(entry.organizer_list, another_list)

    def test_organization_edit_does_not_rearm_cancelled_reminder_schedule(self):
        organizer_list = OrganizerList.objects.create(name="Appointments")
        entry = Entry.objects.create(body="Old appointment", kind=Entry.Kind.REMINDER)
        appointment = (timezone.now() + timedelta(days=1)).replace(second=0, microsecond=0)
        schedule = ReminderSchedule.objects.create(
            entry=entry,
            appointment_at=appointment,
            lead_seconds=900,
            send_at=appointment - timedelta(minutes=15),
            state=ReminderSchedule.State.CANCELLED,
            attempt_count=1,
        )
        response = self.client.post(
            reverse("organizer:edit", args=[entry.pk]),
            {
                "body": entry.body,
                "kind": Entry.Kind.REMINDER,
                "tags": [self.exam.pk],
                "organizer_list": organizer_list.pk,
                "due_local": "",
                "appointment_local": appointment.strftime("%Y-%m-%dT%H:%M"),
                "lead_minutes": "15",
                "timezone_name": "UTC",
            },
        )

        self.assertRedirects(response, reverse("organizer:inbox"))
        schedule.refresh_from_db()
        self.assertEqual(schedule.state, ReminderSchedule.State.CANCELLED)
        self.assertEqual(schedule.attempt_count, 1)

    def test_inbox_filter_uses_or_matching_once_per_entry_and_clear_restores_all(self):
        exam_only = Entry.objects.create(body="Exam prep", kind=Entry.Kind.NOTE)
        both = Entry.objects.create(body="Exam deadline", kind=Entry.Kind.TASK)
        deadline_only = Entry.objects.create(body="Project due", kind=Entry.Kind.REMINDER)
        untagged = Entry.objects.create(body="A note", kind=Entry.Kind.NOTE)
        exam_only.tags.add(self.exam)
        both.tags.add(self.exam, self.deadline)
        deadline_only.tags.add(self.deadline)

        response = self.client.get(
            reverse("organizer:inbox"), {"tags": ["exam", "deadline"]}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {entry.pk for entry in response.context["entries"]},
            {exam_only.pk, both.pk, deadline_only.pk},
        )
        self.assertEqual(
            response.content.decode().count("Exam deadline"),
            1,
        )
        self.assertContains(response, 'value="exam" selected')
        self.assertContains(response, 'value="deadline" selected')

        cleared = self.client.get(reverse("organizer:inbox"))
        self.assertEqual(
            {entry.pk for entry in cleared.context["entries"]},
            {exam_only.pk, both.pk, deadline_only.pk, untagged.pk},
        )

    def test_edit_preserves_task_due_time_when_only_organization_changes(self):
        organizer_list = OrganizerList.objects.create(name="Study")
        due_at = (timezone.now() + timedelta(days=1)).replace(second=0, microsecond=0)
        entry = Entry.objects.create(
            body="Submit the assignment",
            kind=Entry.Kind.TASK,
            due_at=due_at,
        )
        edit_url = reverse("organizer:edit", args=[entry.pk])
        edit_page = self.client.get(edit_url)
        due_local = edit_page.context["form"]["due_local"].value()

        response = self.client.post(
            edit_url,
            {
                "body": entry.body,
                "kind": Entry.Kind.TASK,
                "tags": [self.deadline.pk],
                "organizer_list": organizer_list.pk,
                "due_local": due_local,
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "UTC",
            },
        )

        self.assertRedirects(response, reverse("organizer:inbox"))
        entry.refresh_from_db()
        self.assertEqual(entry.due_at, due_at)
        self.assertEqual(entry.kind, Entry.Kind.TASK)
        self.assertSetEqual(set(entry.tags.all()), {self.deadline})
        self.assertEqual(entry.organizer_list, organizer_list)

    def test_organization_edit_preserves_repeated_dst_instant(self):
        local_timezone = ZoneInfo("America/New_York")
        repeated_time = datetime(
            2026, 11, 1, 1, 30,
            tzinfo=local_timezone,
            fold=1,
        )
        utc_repeated_time = repeated_time.astimezone(datetime_timezone.utc)

        task = Entry.objects.create(
            body="Study at repeated local time",
            kind=Entry.Kind.TASK,
            due_at=utc_repeated_time,
        )
        task_response = self.client.post(
            reverse("organizer:edit", args=[task.pk]),
            {
                "body": task.body,
                "kind": Entry.Kind.TASK,
                "tags": [self.deadline.pk],
                "organizer_list": "",
                "due_local": "2026-11-01T01:30",
                "appointment_local": "",
                "lead_minutes": "",
                "timezone_name": "America/New_York",
            },
        )
        self.assertRedirects(task_response, reverse("organizer:inbox"))
        task.refresh_from_db()
        self.assertEqual(task.due_at, utc_repeated_time)

        reminder = Entry.objects.create(
            body="Meet at repeated local time",
            kind=Entry.Kind.REMINDER,
        )
        schedule = ReminderSchedule.objects.create(
            entry=reminder,
            appointment_at=utc_repeated_time,
            lead_seconds=900,
            send_at=utc_repeated_time - timedelta(minutes=15),
            state=ReminderSchedule.State.ACCEPTED,
        )
        reminder_response = self.client.post(
            reverse("organizer:edit", args=[reminder.pk]),
            {
                "body": reminder.body,
                "kind": Entry.Kind.REMINDER,
                "tags": [self.exam.pk],
                "organizer_list": "",
                "due_local": "",
                "appointment_local": "2026-11-01T01:30",
                "lead_minutes": "15",
                "timezone_name": "America/New_York",
            },
        )
        self.assertRedirects(reminder_response, reverse("organizer:inbox"))
        schedule.refresh_from_db()
        self.assertEqual(schedule.appointment_at, utc_repeated_time)
        self.assertEqual(schedule.lead_seconds, 900)
        self.assertEqual(schedule.state, ReminderSchedule.State.ACCEPTED)

    def test_unknown_filter_tag_is_rejected_without_hiding_inbox(self):
        entry = Entry.objects.create(body="Keep visible", kind=Entry.Kind.NOTE)
        response = self.client.get(reverse("organizer:inbox"), {"tags": "not-a-tag"})

        self.assertEqual(response.status_code, 200)
        self.assertIn(entry, response.context["entries"])
        self.assertTrue(response.context["tag_form"].errors)

    def test_list_create_and_mixed_kind_detail(self):
        created = self.client.post(reverse("organizer:lists"), {"name": "Semester"})
        organizer_list = OrganizerList.objects.get(name="Semester")
        self.assertRedirects(
            created, reverse("organizer:list-detail", args=[organizer_list.pk])
        )

        entries = [
            Entry.objects.create(body="Read chapter", kind=Entry.Kind.NOTE),
            Entry.objects.create(body="Submit essay", kind=Entry.Kind.TASK),
            Entry.objects.create(body="Meet advisor", kind=Entry.Kind.REMINDER),
        ]
        for entry in entries:
            entry.organizer_list = organizer_list
            entry.save(update_fields=["organizer_list"])

        response = self.client.get(
            reverse("organizer:list-detail", args=[organizer_list.pk])
        )
        self.assertEqual(
            {entry.pk for entry in response.context["entries"]},
            {entry.pk for entry in entries},
        )
        for body in ("Read chapter", "Submit essay", "Meet advisor"):
            self.assertContains(response, body)

    def test_duplicate_list_name_retains_input(self):
        OrganizerList.objects.create(name="Study")
        response = self.client.post(reverse("organizer:lists"), {"name": "study"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["name"].value(), "study")
        self.assertIn("already exists", response.content.decode())
        self.assertEqual(OrganizerList.objects.count(), 1)

    def test_edit_database_failure_rolls_back_relations_and_retains_retry_choices(self):
        saved_list = OrganizerList.objects.create(name="Saved")
        attempted_list = OrganizerList.objects.create(name="Attempted")
        entry = Entry.objects.create(body="Existing note", kind=Entry.Kind.NOTE)
        entry.tags.add(self.exam)
        entry.organizer_list = saved_list
        entry.save(update_fields=["organizer_list"])
        payload = {
            "body": entry.body,
            "kind": Entry.Kind.NOTE,
            "tags": [self.urgent.pk],
            "organizer_list": attempted_list.pk,
            "due_local": "",
            "appointment_local": "",
            "lead_minutes": "",
            "timezone_name": "UTC",
        }

        with patch(
            "organizer.views.reconcile_schedule",
            side_effect=DatabaseError("write failed"),
        ):
            response = self.client.post(
                reverse("organizer:edit", args=[entry.pk]), payload
            )

        entry.refresh_from_db()
        self.assertEqual(set(entry.tags.values_list("pk", flat=True)), {self.exam.pk})
        self.assertEqual(entry.organizer_list, saved_list)
        form = response.context["form"]
        self.assertEqual(form["tags"].value(), [str(self.urgent.pk)])
        self.assertEqual(form["organizer_list"].value(), str(attempted_list.pk))
        self.assertIn("couldn't save this item", form.non_field_errors()[0])

    def test_list_persistence_failure_preserves_name(self):
        with patch(
            "organizer.forms.OrganizerList.save",
            side_effect=DatabaseError("write failed"),
        ):
            response = self.client.post(
                reverse("organizer:lists"), {"name": "Retry this list"}
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["name"].value(), "Retry this list")
        self.assertIn(
            "couldn't create this list",
            response.context["form"].non_field_errors()[0],
        )
        self.assertFalse(OrganizerList.objects.exists())
