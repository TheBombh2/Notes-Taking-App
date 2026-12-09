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

from organizer.models import ChatTurn, Entry
from organizer.services.chat import (
    ChatServiceError,
    LocalChatAdapter,
    PENDING_TURN_GRACE_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    format_grounded_answer,
    process_chat_turn,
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
