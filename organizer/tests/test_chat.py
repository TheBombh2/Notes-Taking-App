import json
import tempfile
from datetime import datetime, timedelta, timezone as datetime_timezone
from django.db import IntegrityError, transaction
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from organizer.models import ChatAction, ChatTurn, Entry, ReminderSchedule
from organizer.services.chat import (
    ChatServiceError,
    LocalChatAdapter,
    PENDING_TURN_GRACE_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    format_grounded_answer,
    parse_local_wall_time,
    process_chat_turn,
    target_snapshot,
    validate_mutation_command,
)


class ChatModelAndViewTests(TestCase):
    def test_only_one_pending_turn_can_exist(self):
        ChatTurn.objects.create(user_text="First")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ChatTurn.objects.create(user_text="Second")

    def test_chat_page_restores_chronological_history_and_empty_state(self):
        response = self.client.get(reverse("organizer:chat"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Start with a question.")
        first = ChatTurn.objects.create(user_text="First")
        second = ChatTurn.objects.create(
            user_text="Second",
            status=ChatTurn.Status.COMPLETE,
            assistant_text="Done",
            completed_at=timezone.now(),
        )
        response = self.client.get(reverse("organizer:chat"))
        turns = list(response.context["turns"])
        self.assertEqual(turns, [first, second])

    def test_submit_creates_failed_unavailable_turn_and_keeps_saved_item(self):
        Entry.objects.create(body="Keep this task", kind=Entry.Kind.TASK)
        with patch(
            "organizer.views.process_chat_turn",
            side_effect=lambda turn, timezone_name: (
                setattr(turn, "status", ChatTurn.Status.FAILED),
                setattr(turn, "failure_code", ChatTurn.FailureCode.RUNTIME_UNAVAILABLE),
                setattr(turn, "completed_at", timezone.now()),
                turn.save(update_fields=["status", "failure_code", "completed_at"]),
            ),
        ):
            response = self.client.post(
                reverse("organizer:chat-turn"),
                {"message": "What is due?"},
            )
        self.assertRedirects(response, reverse("organizer:chat"))
        turn = ChatTurn.objects.get()
        self.assertEqual(turn.status, ChatTurn.Status.FAILED)
        self.assertEqual(turn.failure_code, ChatTurn.FailureCode.RUNTIME_UNAVAILABLE)
        self.assertEqual(turn.user_text, "What is due?")
        self.assertTrue(Entry.objects.filter(body="Keep this task").exists())

    def test_duplicate_pending_submission_is_rejected(self):
        ChatTurn.objects.create(user_text="Still pending")
        response = self.client.post(
            reverse("organizer:chat-turn"),
            {"message": "Another question"},
        )
        self.assertRedirects(response, reverse("organizer:chat"))
        self.assertEqual(ChatTurn.objects.count(), 1)

    def test_clear_removes_only_chat_and_saved_entries_remain(self):
        ChatTurn.objects.create(
            user_text="Question",
            status=ChatTurn.Status.COMPLETE,
            assistant_text="Answer",
            completed_at=timezone.now(),
        )
        Entry.objects.create(body="Saved note", kind=Entry.Kind.NOTE)
        response = self.client.post(reverse("organizer:chat-clear"))
        self.assertRedirects(response, reverse("organizer:chat"))
        self.assertFalse(ChatTurn.objects.exists())
        self.assertTrue(Entry.objects.filter(body="Saved note").exists())

    def test_stale_pending_turn_is_marked_interrupted(self):
        turn = ChatTurn.objects.create(user_text="Interrupted")
        ChatTurn.objects.filter(pk=turn.pk).update(
            created_at=timezone.now()
            - timedelta(seconds=REQUEST_TIMEOUT_SECONDS + PENDING_TURN_GRACE_SECONDS + 1)
        )
        response = self.client.get(reverse("organizer:chat"))
        self.assertEqual(response.status_code, 200)
        turn.refresh_from_db()
        self.assertEqual(turn.status, ChatTurn.Status.FAILED)
        self.assertEqual(turn.failure_code, ChatTurn.FailureCode.INFERENCE_INTERRUPTED)


class ChatServiceFailureTests(TestCase):
    def test_unavailable_timeout_and_invalid_output_finalize_failed_turn(self):
        codes = [
            ChatTurn.FailureCode.RUNTIME_UNAVAILABLE,
            ChatTurn.FailureCode.TIMEOUT,
            ChatTurn.FailureCode.INVALID_OUTPUT,
        ]
        class FailingAdapter:
            def infer(self, current_message, recent):
                raise ChatServiceError(codes.pop(0))

        for code in [
            ChatTurn.FailureCode.RUNTIME_UNAVAILABLE,
            ChatTurn.FailureCode.TIMEOUT,
            ChatTurn.FailureCode.INVALID_OUTPUT,
        ]:
            turn = ChatTurn.objects.create(user_text="Question")
            adapter = FailingAdapter()
            process_chat_turn(turn, "UTC", adapter=adapter)
            turn.refresh_from_db()
            self.assertEqual(turn.status, ChatTurn.Status.FAILED)
            self.assertIn(turn.failure_code, {
                ChatTurn.FailureCode.RUNTIME_UNAVAILABLE,
                ChatTurn.FailureCode.TIMEOUT,
                ChatTurn.FailureCode.INVALID_OUTPUT,
            })

    def test_null_model_response_is_invalid_output(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'null'
        adapter = LocalChatAdapter(timeout=1)
        with patch("organizer.services.chat.urllib.request.urlopen", return_value=response):
            with self.assertRaises(ChatServiceError) as raised:
                adapter.infer("Question", [])
        self.assertEqual(raised.exception.failure_code, ChatTurn.FailureCode.INVALID_OUTPUT)

    def test_invalid_enum_types_finalize_turn_as_invalid_output(self):
        intent = {
            "intent": [],
            "kind": "task",
            "date_window": "all",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "model": "qwen3:1.7b",
            "message": {"content": json.dumps(intent)},
        }).encode("utf-8")
        turn = ChatTurn.objects.create(user_text="What tasks are due?")
        with patch("organizer.services.chat.urllib.request.urlopen", return_value=response):
            process_chat_turn(turn, "UTC", adapter=LocalChatAdapter())
        turn.refresh_from_db()
        self.assertEqual(turn.status, ChatTurn.Status.FAILED)
        self.assertEqual(turn.failure_code, ChatTurn.FailureCode.INVALID_OUTPUT)

    def test_adapter_can_force_cpu_without_thinking(self):
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "all",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "model": "qwen3:1.7b",
            "message": {"content": json.dumps(intent)},
        }).encode("utf-8")
        captured = {}

        def fake_urlopen(request, timeout):
            captured["payload"] = json.loads(request.data)
            return response

        with patch("organizer.services.chat.urllib.request.urlopen", side_effect=fake_urlopen):
            LocalChatAdapter(num_gpu=0).infer("What tasks are due?", [])
        self.assertEqual(captured["payload"]["options"]["num_gpu"], 0)
        self.assertFalse(captured["payload"]["think"])

    def test_runtime_availability_requires_the_configured_model(self):
        response = MagicMock()
        response.status = 200
        response.__enter__.return_value.read.return_value = b'{"models":[{"name":"other-model"}]}'
        adapter = LocalChatAdapter()
        with patch("organizer.services.chat.urllib.request.urlopen", return_value=response):
            self.assertFalse(adapter.runtime_available())

    def test_grounded_answer_formats_dates_in_device_timezone(self):
        entry = Entry.objects.create(
            body="Late task",
            kind=Entry.Kind.TASK,
            due_at=datetime(2026, 12, 10, 1, 0, tzinfo=datetime_timezone.utc),
        )
        answer = format_grounded_answer(
            [entry],
            {"intent": "query"},
            timezone_name="America/New_York",
        )
        self.assertIn("2026-12-09 08:00 PM", answer)


class ChatMutationLifecycleTests(TestCase):
    def mutation_adapter(self, command):
        adapter = MagicMock()
        adapter.infer_mutation.return_value = (command, "test-model")
        return adapter

    def test_edit_mutation_requires_an_actual_change(self):
        command = {
            "action_kind": "edit_task",
            "target_kind": "task",
            "target_keywords": ["chemistry"],
            "clear_due": False,
            "explicit_complete": False,
        }
        with self.assertRaises(ChatServiceError):
            validate_mutation_command(command)

    def test_ambiguous_dst_wall_time_requires_clarification(self):
        self.assertIsNone(parse_local_wall_time(
            "2026-11-01T01:30",
            "America/New_York",
        ))

    def test_natural_language_create_routes_through_mutation_adapter(self):
        command = {
            "action_kind": "create_task",
            "body": "Buy notebook",
            "target_keywords": [],
            "clear_due": False,
            "explicit_complete": False,
        }
        turn = ChatTurn.objects.create(user_text="I need to buy a notebook")
        adapter = self.mutation_adapter(command)
        process_chat_turn(turn, "UTC", adapter=adapter)
        adapter.infer_mutation.assert_called_once()

    def test_create_task_preview_requires_confirmation_and_keeps_undated(self):
        command = {
            "action_kind": "create_task",
            "body": "Buy notebook",
            "target_keywords": [],
            "clear_due": False,
            "explicit_complete": False,
        }
        turn = ChatTurn.objects.create(user_text="Create a task to buy notebook")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertIn("not set", action.preview)
        self.assertFalse(Entry.objects.filter(body="Buy notebook").exists())
        response = self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        self.assertRedirects(response, reverse("organizer:chat"))
        entry = Entry.objects.get(body="Buy notebook")
        self.assertEqual(entry.kind, Entry.Kind.TASK)
        self.assertIsNone(entry.due_at)

    def test_create_reminder_without_time_requests_clarification(self):
        command = {
            "action_kind": "create_reminder",
            "body": "Study biology",
            "target_keywords": [],
            "clear_due": False,
            "explicit_complete": False,
        }
        turn = ChatTurn.objects.create(user_text="Remind me to study biology")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.NEEDS_CLARIFICATION)
        self.assertFalse(Entry.objects.filter(body="Study biology").exists())

    def test_create_reminder_preview_and_confirmation_save_lead(self):
        command = {
            "action_kind": "create_reminder",
            "body": "Study biology",
            "appointment_local": "2026-12-10T15:30",
            "lead_seconds": 900,
            "target_keywords": [],
            "clear_due": False,
            "explicit_complete": False,
        }
        turn = ChatTurn.objects.create(user_text="Remind me to study biology at 3:30 pm")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertIn("15 minutes", action.preview)
        response = self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        self.assertRedirects(response, reverse("organizer:chat"))
        reminder = Entry.objects.get(body="Study biology")
        self.assertEqual(reminder.kind, Entry.Kind.REMINDER)
        self.assertEqual(reminder.reminder_schedule.lead_seconds, 900)

    def test_edit_task_preview_confirmation_updates_body_and_due_time(self):
        task = Entry.objects.create(body="Old chemistry title", kind=Entry.Kind.TASK)
        command = {
            "action_kind": "edit_task",
            "change_body": "Submit chemistry lab",
            "due_local": "2026-12-10T16:00",
            "target_kind": "task",
            "target_keywords": ["chemistry"],
            "clear_due": False,
            "explicit_complete": False,
        }
        turn = ChatTurn.objects.create(user_text="Change my chemistry task")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        response = self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        self.assertRedirects(response, reverse("organizer:chat"))
        task.refresh_from_db()
        self.assertEqual(task.body, "Submit chemistry lab")
        self.assertIsNotNone(task.due_at)

    def test_unique_explicit_completion_applies_immediately(self):
        task = Entry.objects.create(body="Submit chemistry lab", kind=Entry.Kind.TASK)
        command = {
            "action_kind": "complete_task",
            "target_kind": "task",
            "target_keywords": ["chemistry"],
            "clear_due": False,
            "explicit_complete": True,
        }
        turn = ChatTurn.objects.create(user_text="Complete my chemistry lab task")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        task.refresh_from_db()
        action = ChatAction.objects.get(source_turn=turn)
        self.assertIsNotNone(task.completed_at)
        self.assertEqual(action.status, ChatAction.Status.APPLIED)

    def test_ambiguous_completion_requires_numbered_selection(self):
        Entry.objects.create(body="Study biology", kind=Entry.Kind.TASK)
        Entry.objects.create(body="Study chemistry", kind=Entry.Kind.TASK)
        command = {
            "action_kind": "complete_task",
            "target_kind": "task",
            "target_keywords": ["study"],
            "clear_due": False,
            "explicit_complete": True,
        }
        turn = ChatTurn.objects.create(user_text="Complete my study task")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_SELECTION)
        self.assertEqual(len(action.candidate_entry_ids), 2)
        self.assertFalse(Entry.objects.filter(completed_at__isnull=False).exists())

    def test_cancel_confirmation_keeps_reminder_entry(self):
        reminder = Entry.objects.create(body="Lab check-in", kind=Entry.Kind.REMINDER)
        appointment = timezone.now() + timedelta(days=1)
        ReminderSchedule.objects.create(
            entry=reminder,
            appointment_at=appointment,
            lead_seconds=900,
            send_at=appointment - timedelta(minutes=15),
            state=ReminderSchedule.State.PENDING,
        )
        action = ChatAction.objects.create(
            source_turn=ChatTurn.objects.create(user_text="Cancel reminder"),
            action_kind="cancel_reminder",
            payload={"action_kind": "cancel_reminder"},
            status=ChatAction.Status.AWAITING_CONFIRMATION,
            target_entry=reminder,
            target_snapshot={
                "body": reminder.body,
                "kind": reminder.kind,
                "due_at": None,
                "completed_at": None,
                "schedule": {
                    "appointment_at": reminder.reminder_schedule.appointment_at.isoformat(),
                    "lead_seconds": 900,
                    "send_at": reminder.reminder_schedule.send_at.isoformat(),
                    "state": ReminderSchedule.State.PENDING,
                },
            },
        )
        response = self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        self.assertRedirects(response, reverse("organizer:chat"))
        reminder.refresh_from_db()
        reminder.reminder_schedule.refresh_from_db()
        self.assertTrue(Entry.objects.filter(pk=reminder.pk).exists())
        self.assertEqual(reminder.reminder_schedule.state, ReminderSchedule.State.CANCELLED)

    def test_invalid_edit_appointment_is_not_applied_as_unchanged(self):
        reminder = Entry.objects.create(body="Study meeting", kind=Entry.Kind.REMINDER)
        appointment = timezone.now() + timedelta(days=1)
        ReminderSchedule.objects.create(
            entry=reminder,
            appointment_at=appointment,
            lead_seconds=900,
            send_at=appointment - timedelta(minutes=15),
            state=ReminderSchedule.State.PENDING,
        )
        action = ChatAction.objects.create(
            source_turn=ChatTurn.objects.create(user_text="Edit study meeting"),
            action_kind="edit_reminder",
            payload={
                "action_kind": "edit_reminder",
                "appointment_local": "2026-11-01T01:30",
            },
            status=ChatAction.Status.AWAITING_CONFIRMATION,
            target_entry=reminder,
            target_snapshot=target_snapshot(reminder),
        )
        response = self.client.post(
            reverse("organizer:chat-action-confirm", args=[action.id]),
            HTTP_COOKIE="device_timezone=America/New_York",
        )
        self.assertRedirects(response, reverse("organizer:chat"))
        reminder.reminder_schedule.refresh_from_db()
        action.refresh_from_db()
        self.assertEqual(reminder.reminder_schedule.appointment_at, appointment)
        self.assertEqual(action.status, ChatAction.Status.FAILED)

    def test_delete_and_stale_confirmation_have_no_partial_write(self):
        entry = Entry.objects.create(body="Delete me", kind=Entry.Kind.NOTE)
        action = ChatAction.objects.create(
            source_turn=ChatTurn.objects.create(user_text="Delete note"),
            action_kind="delete_entry",
            payload={"action_kind": "delete_entry"},
            status=ChatAction.Status.AWAITING_CONFIRMATION,
            target_entry=entry,
            target_snapshot={"body": "Old body", "kind": "note", "due_at": None, "completed_at": None, "schedule": None},
        )
        response = self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        self.assertRedirects(response, reverse("organizer:chat"))
        action.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.FAILED)
        self.assertTrue(Entry.objects.filter(pk=entry.pk, body="Delete me").exists())


class ChatBenchmarkTests(TestCase):
    def test_benchmark_requires_exactly_100_prompts(self):
        with tempfile.TemporaryDirectory() as directory:
            prompt_path = Path(directory) / "prompts.json"
            prompt_path.write_text(json.dumps([{"prompt": "Question", "expected": {}}]), encoding="utf-8")
            with self.assertRaises(CommandError):
                call_command(
                    "benchmark_chat",
                    prompts=str(prompt_path),
                    device="test laptop",
                    output=str(Path(directory) / "report.json"),
                )

    def test_benchmark_reports_exact_results_and_median(self):
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "today",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        prompts = [{"prompt": f"Question {index}", "expected": intent} for index in range(100)]

        fake_adapter = MagicMock()
        fake_adapter.base_url = "http://127.0.0.1:11434"
        fake_adapter.model_id = "test-model"
        fake_adapter.runtime_available.return_value = True
        fake_adapter.infer.return_value = (intent, "test-model")

        def fake_urlopen(*args, **kwargs):
            response = MagicMock()
            request_url = getattr(args[0], "full_url", args[0])
            if "/api/version" in request_url:
                response.__enter__.return_value.read.return_value = b'{"version":"test"}'
            elif "/api/tags" in request_url:
                response.__enter__.return_value.read.return_value = (
                    b'{"models":[{"name":"test-model","digest":"test-digest"}]}'
                )
            else:
                raise AssertionError(f"Unexpected Ollama request: {request_url}")
            return response

        with tempfile.TemporaryDirectory() as directory:
            prompt_path = Path(directory) / "prompts.json"
            prompt_path.write_text(json.dumps(prompts), encoding="utf-8")
            report_path = Path(directory) / "report.json"
            with patch(
                "organizer.management.commands.benchmark_chat.LocalChatAdapter",
                return_value=fake_adapter,
            ) as adapter_factory, patch(
                "organizer.management.commands.benchmark_chat.urllib.request.urlopen",
                side_effect=fake_urlopen,
            ):
                call_command(
                    "benchmark_chat",
                    prompts=str(prompt_path),
                    device="test laptop",
                    output=str(report_path),
                )
            adapter_factory.assert_called_once_with(num_gpu=0)

            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["prompt_count"], 100)
            self.assertEqual(report["parsing_pass_count"], 100)
            self.assertEqual(report["parsing_fail_count"], 0)
            self.assertEqual(report["parsing_accuracy_percent"], 100)
            self.assertIsNotNone(report["median_answer_seconds"])
            self.assertFalse(report["representative_4_8_gb"])
            self.assertEqual(report["context"]["num_gpu"], 0)
            self.assertFalse(report["context"]["think"])
            self.assertEqual(report["model_digest"], "test-digest")

    def test_benchmark_excludes_failed_prompts_from_latency(self):
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "today",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        prompts = [{"prompt": f"Question {index}", "expected": intent} for index in range(100)]
        fake_adapter = MagicMock()
        fake_adapter.base_url = "http://127.0.0.1:11434"
        fake_adapter.model_id = "test-model"
        fake_adapter.runtime_available.return_value = True
        fake_adapter.infer.side_effect = [RuntimeError("inference failed")] + [
            (intent, "test-model") for _ in range(99)
        ]

        def fake_urlopen(*args, **kwargs):
            response = MagicMock()
            request_url = getattr(args[0], "full_url", args[0])
            if "/api/version" in request_url:
                response.__enter__.return_value.read.return_value = b'{"version":"test"}'
            elif "/api/tags" in request_url:
                response.__enter__.return_value.read.return_value = (
                    b'{"models":[{"name":"test-model","digest":"test-digest"}]}'
                )
            else:
                raise AssertionError(f"Unexpected Ollama request: {request_url}")
            return response

        with tempfile.TemporaryDirectory() as directory:
            prompt_path = Path(directory) / "prompts.json"
            prompt_path.write_text(json.dumps(prompts), encoding="utf-8")
            report_path = Path(directory) / "report.json"
            with patch(
                "organizer.management.commands.benchmark_chat.LocalChatAdapter",
                return_value=fake_adapter,
            ), patch(
                "organizer.management.commands.benchmark_chat.urllib.request.urlopen",
                side_effect=fake_urlopen,
            ):
                call_command(
                    "benchmark_chat",
                    prompts=str(prompt_path),
                    device="test laptop",
                    output=str(report_path),
                )

            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["parsing_fail_count"], 1)
            self.assertEqual(len(report["latency_seconds"]), 99)
