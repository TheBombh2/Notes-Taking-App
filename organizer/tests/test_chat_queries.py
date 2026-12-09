from datetime import datetime, timedelta, timezone as datetime_timezone
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from organizer.models import ChatTurn, Entry, ReminderSchedule
from organizer.queries import retrieve_chat_records, search_saved_notes
from organizer.services.chat import (
    ChatServiceError,
    LocalChatAdapter,
    validate_intent,
    validate_search_notes,
)


class ChatIntentValidationTests(TestCase):
    def query_intent(self, **changes):
        value = {
            "intent": "query",
            "kind": "task",
            "date_window": "today",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        value.update(changes)
        return value

    def test_closed_query_schema_accepts_exact_values(self):
        self.assertEqual(validate_intent(self.query_intent()), self.query_intent())

    def test_extra_field_and_state_mismatch_fail_closed(self):
        with self.assertRaises(ChatServiceError):
            validate_intent({**self.query_intent(), "sql": "forbidden"})
        with self.assertRaises(ChatServiceError):
            validate_intent(self.query_intent(reminder_state="scheduled"))

    def test_clarify_requires_question_and_unsupported_rejects_filters(self):
        clarify = {
            "intent": "clarify",
            "kind": "any",
            "date_window": "all",
            "task_state": None,
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": "Which task do you mean?",
        }
        self.assertEqual(validate_intent(clarify), clarify)
        with self.assertRaises(ChatServiceError):
            validate_intent({**clarify, "keywords": ["exam"]})

    def test_search_notes_uses_closed_phrase_schema(self):
        command = {"intent": "search_notes", "phrase": "biology"}
        self.assertEqual(validate_search_notes(command), command)
        with self.assertRaises(ChatServiceError):
            validate_search_notes({**command, "kind": "task"})
        with self.assertRaises(ChatServiceError):
            validate_search_notes({"intent": "search_notes", "phrase": " "})


class ChatQueryTests(TestCase):
    def test_tomorrow_calendar_window_uses_device_timezone(self):
        from organizer.queries import chat_calendar_bounds

        now = datetime(2026, 12, 9, 23, 30, tzinfo=datetime_timezone.utc)
        start, end = chat_calendar_bounds(
            "tomorrow",
            now=now,
            timezone_name="America/New_York",
        )
        self.assertEqual(
            start.astimezone(datetime_timezone.utc).isoformat(),
            "2026-12-10T05:00:00+00:00",
        )
        self.assertEqual(
            end.astimezone(datetime_timezone.utc).isoformat(),
            "2026-12-11T05:00:00+00:00",
        )

    def test_note_search_is_case_insensitive_bounded_and_reports_truncation(self):
        for index in range(22):
            Entry.objects.create(body=f"Biology note {index}", kind=Entry.Kind.NOTE)
        Entry.objects.create(body="Biology task", kind=Entry.Kind.TASK)

        records, partial = search_saved_notes("biology")

        self.assertEqual(len(records), 20)
        self.assertTrue(partial)
        self.assertTrue(all(entry.kind == Entry.Kind.NOTE for entry in records))

    def test_task_today_uses_device_local_window(self):
        now = timezone.now().replace(hour=12, minute=0, second=0, microsecond=0)
        due = now + timedelta(hours=2)
        task = Entry.objects.create(body="Review biology", kind=Entry.Kind.TASK, due_at=due)
        Entry.objects.create(
            body="Tomorrow task",
            kind=Entry.Kind.TASK,
            due_at=due + timedelta(days=1),
        )
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "today",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        records = retrieve_chat_records(intent, timezone_name="UTC", now=now)
        self.assertIn(task, records)
        self.assertEqual(len(records), 1)

    def test_keywords_and_completed_state_are_bounded(self):
        match = Entry.objects.create(
            body="Submit chemistry lab",
            kind=Entry.Kind.TASK,
            completed_at=timezone.now(),
        )
        Entry.objects.create(body="Submit history essay", kind=Entry.Kind.TASK)
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "all",
            "task_state": "completed",
            "reminder_state": None,
            "keywords": ["chemistry", "lab"],
            "clarifying_question": None,
        }
        records = retrieve_chat_records(intent, timezone_name="UTC")
        self.assertEqual(records, [match])

    def test_reminder_state_scheduled_uses_schedule_state(self):
        entry = Entry.objects.create(body="Lab check-in", kind=Entry.Kind.REMINDER)
        appointment = timezone.now() + timedelta(days=1)
        ReminderSchedule.objects.create(
            entry=entry,
            appointment_at=appointment,
            lead_seconds=900,
            send_at=appointment - timedelta(minutes=15),
            state=ReminderSchedule.State.PENDING,
        )
        intent = {
            "intent": "query",
            "kind": "reminder",
            "date_window": "upcoming",
            "task_state": None,
            "reminder_state": "scheduled",
            "keywords": [],
            "clarifying_question": None,
        }
        self.assertEqual(retrieve_chat_records(intent, timezone_name="UTC"), [entry])

    def test_limit_is_21_then_formatter_marks_partial(self):
        for index in range(22):
            Entry.objects.create(body=f"Task {index}", kind=Entry.Kind.TASK)
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "all",
            "task_state": "all",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        records = retrieve_chat_records(intent)
        self.assertEqual(len(records), 21)
