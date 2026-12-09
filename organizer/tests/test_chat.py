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

from organizer.models import ChatAction, ChatTurn, Entry, OrganizerList, ReminderSchedule, Tag
from organizer.services.chat import (
    INTENT_SCHEMA,
    MUTATION_COMMAND_SCHEMA,
    SEARCH_NOTES_SCHEMA,
    ChatServiceError,
    LocalChatAdapter,
    PENDING_TURN_GRACE_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    SearchNotesDTO,
    format_grounded_answer,
    local_date_context,
    parse_local_wall_time,
    process_chat_turn,
    strip_reasoning_blocks,
    target_snapshot,
    validate_mutation_command,
    validate_search_notes,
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
    def test_pydantic_schemas_are_closed_and_think_blocks_are_stripped(self):
        self.assertFalse(INTENT_SCHEMA.get("additionalProperties", True))
        self.assertFalse(MUTATION_COMMAND_SCHEMA.get("additionalProperties", True))
        self.assertFalse(SEARCH_NOTES_SCHEMA.get("additionalProperties", True))
        content = "<think>private reasoning</think>\n{\"intent\":\"unsupported\"}"
        self.assertEqual(
            strip_reasoning_blocks(content),
            "{\"intent\":\"unsupported\"}",
        )

    def test_local_date_context_contains_weekday_date_time_and_timezone(self):
        context = local_date_context("America/New_York")
        self.assertIn("weekday=", context)
        self.assertIn("date=", context)
        self.assertIn("time=", context)
        self.assertIn("timezone=America/New_York", context)
        self.assertIn("tomorrow", context)

    def test_think_block_before_valid_json_is_accepted(self):
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "tomorrow",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "model": "qwen3:1.7b",
            "message": {"content": "<think>reasoning</think>\n" + json.dumps(intent)},
        }).encode("utf-8")
        turn = ChatTurn.objects.create(user_text="What tasks are on tomorrow?")
        with patch("organizer.services.chat.urllib.request.urlopen", return_value=response):
            process_chat_turn(turn, "UTC", adapter=LocalChatAdapter())
        turn.refresh_from_db()
        self.assertEqual(turn.status, ChatTurn.Status.COMPLETE)
        self.assertIn("couldn’t find", turn.assistant_text)

    def test_think_block_before_valid_mutation_json_is_accepted_and_invalid_logs_raw(self):
        valid_reply = MagicMock()
        valid_reply.__enter__.return_value.read.return_value = json.dumps({
            "model": "qwen3:1.7b",
            "message": {
                "content": '<think>calculate date</think>\n{"action_kind":"create_task","body":"go shopping","due_local":"2026-12-10T16:00"}'
            },
        }).encode("utf-8")
        turn = ChatTurn.objects.create(user_text="I have to go shopping tomorrow at 4 p.m.")
        with patch("organizer.services.chat.urllib.request.urlopen", return_value=valid_reply):
            process_chat_turn(turn, "America/New_York", adapter=LocalChatAdapter())
        turn.refresh_from_db()
        self.assertEqual(turn.status, ChatTurn.Status.COMPLETE)
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertEqual(Entry.objects.count(), 0)

        raw_bad = '{"action_kind":"create_task","unexpected":"bad"}'
        invalid_reply = MagicMock()
        invalid_reply.__enter__.return_value.read.return_value = json.dumps({
            "model": "qwen3:1.7b",
            "message": {"content": raw_bad},
        }).encode("utf-8")
        bad_turn = ChatTurn.objects.create(user_text="I have to buy milk tomorrow")
        with self.assertLogs("organizer.services.chat", level="ERROR") as logged, patch(
            "organizer.services.chat.urllib.request.urlopen",
            return_value=invalid_reply,
        ):
            process_chat_turn(bad_turn, "America/New_York", adapter=LocalChatAdapter())
        self.assertIn(raw_bad, "\n".join(logged.output))
        bad_turn.refresh_from_db()
        self.assertEqual(bad_turn.status, ChatTurn.Status.FAILED)
        self.assertEqual(bad_turn.failure_code, ChatTurn.FailureCode.INVALID_OUTPUT)
        self.assertFalse(ChatAction.objects.filter(source_turn=bad_turn).exists())
        self.assertEqual(Entry.objects.count(), 0)

    def test_all_inference_paths_send_schema_and_current_device_context(self):
        intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "tomorrow",
            "task_state": "open",
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }
        replies = [
            {"model": "qwen3:1.7b", "message": {"content": json.dumps(intent)}},
            {"model": "qwen3:1.7b", "message": {"content": '{"intent":"search_notes","phrase":"biology"}'}},
            {"model": "qwen3:1.7b", "message": {"content": '{"action_kind":"create_task","body":"go shopping"}'}},
        ]
        payloads = []

        def fake_urlopen(request, timeout):
            payloads.append(json.loads(request.data))
            response = MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps(replies.pop(0)).encode("utf-8")
            return response

        frozen_now = datetime(2026, 12, 9, 12, 0, tzinfo=datetime_timezone.utc)
        with patch("organizer.services.chat.timezone.now", return_value=frozen_now), patch(
            "organizer.services.chat.urllib.request.urlopen",
            side_effect=fake_urlopen,
        ):
            adapter = LocalChatAdapter()
            adapter.infer("What is on my calendar for tomorrow?", [], "America/New_York")
            adapter.infer_search_notes("Find notes about biology", [], "America/New_York")
            adapter.infer_mutation(
                "I have to go shopping tomorrow at 4 p.m.",
                [],
                "America/New_York",
            )

        schemas = [INTENT_SCHEMA, SearchNotesDTO.model_json_schema(), MUTATION_COMMAND_SCHEMA]
        for payload, schema in zip(payloads, schemas):
            self.assertEqual(payload["format"], schema)
            self.assertEqual(payload["options"]["temperature"], 0)
            self.assertFalse(payload["think"])
            system_prompt = payload["messages"][0]["content"]
            self.assertIn("weekday=Wednesday", system_prompt)
            self.assertIn("date=2026-12-09", system_prompt)
            self.assertIn("time=07:00 AM", system_prompt)
            self.assertIn("timezone=America/New_York", system_prompt)
        self.assertIn("How are you today?", payloads[0]["messages"][0]["content"])
        self.assertIn("What is on my calendar for tomorrow?", payloads[0]["messages"][0]["content"])
        self.assertIn(
            '"kind":"any","date_window":"tomorrow","task_state":"open",'
            '"reminder_state":"scheduled"',
            payloads[0]["messages"][0]["content"],
        )
        self.assertIn('"due_local":"2026-12-10T16:00"', payloads[2]["messages"][0]["content"])
        self.assertIn('"appointment_local":"2026-12-10T15:30"', payloads[2]["messages"][0]["content"])

    def test_unavailable_timeout_and_invalid_output_finalize_failed_turn(self):
        codes = [
            ChatTurn.FailureCode.RUNTIME_UNAVAILABLE,
            ChatTurn.FailureCode.TIMEOUT,
            ChatTurn.FailureCode.INVALID_OUTPUT,
        ]
        class FailingAdapter:
            def infer(self, current_message, recent, timezone_name="UTC"):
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
        with self.assertLogs("organizer.services.chat", level="ERROR") as logged, patch(
            "organizer.services.chat.urllib.request.urlopen",
            return_value=response,
        ):
            with self.assertRaises(ChatServiceError) as raised:
                adapter.infer("Question", [])
        self.assertEqual(raised.exception.failure_code, ChatTurn.FailureCode.INVALID_OUTPUT)
        self.assertIn("null", "\n".join(logged.output))

    def test_outer_invalid_ollama_responses_log_raw_body_and_fail_closed(self):
        cases = [
            ("infer", b"{not-json", "{not-json"),
            ("infer_search_notes", b"[]", "[]"),
            ("infer_mutation", b'{"model":"qwen3:1.7b","message":{"content":123}}', '{"model":"qwen3:1.7b","message":{"content":123}}'),
        ]
        adapter = LocalChatAdapter(timeout=1)
        for method_name, raw_bytes, expected_log in cases:
            response = MagicMock()
            response.__enter__.return_value.read.return_value = raw_bytes
            with self.assertLogs("organizer.services.chat", level="ERROR") as logged, patch(
                "organizer.services.chat.urllib.request.urlopen",
                return_value=response,
            ):
                with self.assertRaises(ChatServiceError) as raised:
                    getattr(adapter, method_name)("Prompt", [], "UTC")
            self.assertEqual(raised.exception.failure_code, ChatTurn.FailureCode.INVALID_OUTPUT)
            self.assertIn(expected_log, "\n".join(logged.output))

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
        raw_response = json.dumps(intent)
        with self.assertLogs("organizer.services.chat", level="ERROR") as logged, patch(
            "organizer.services.chat.urllib.request.urlopen",
            return_value=response,
        ):
            process_chat_turn(turn, "UTC", adapter=LocalChatAdapter())
        self.assertIn(raw_response, "\n".join(logged.output))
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
        self.assertEqual(captured["payload"]["options"]["temperature"], 0)
        self.assertEqual(captured["payload"]["format"], INTENT_SCHEMA)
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


class ChatIntentRoutingTests(TestCase):
    def test_calendar_search_and_chitchat_use_read_only_intents(self):
        calendar_intent = {
            "intent": "query",
            "kind": "any",
            "date_window": "tomorrow",
            "task_state": "open",
            "reminder_state": "scheduled",
            "keywords": [],
            "clarifying_question": None,
        }
        search_intent = {
            "intent": "query",
            "kind": "task",
            "date_window": "all",
            "task_state": "open",
            "reminder_state": None,
            "keywords": ["chemistry"],
            "clarifying_question": None,
        }
        unsupported_intent = {
            "intent": "unsupported",
            "kind": "any",
            "date_window": "all",
            "task_state": None,
            "reminder_state": None,
            "keywords": [],
            "clarifying_question": None,
        }

        class Adapter:
            def __init__(self):
                self.read_requests = []
                self.mutation_requests = []
                self.intents = []

            def infer(self, prompt, recent, timezone_name="UTC"):
                self.read_requests.append((prompt, timezone_name))
                if "calendar" in prompt:
                    intent = calendar_intent
                elif "chemistry" in prompt:
                    intent = search_intent
                else:
                    intent = unsupported_intent
                self.intents.append(intent)
                return intent, "test-model"

            def infer_mutation(self, prompt, recent, timezone_name="UTC"):
                self.mutation_requests.append(prompt)
                raise AssertionError("A read-only prompt was routed as a mutation")

            def infer_search_notes(self, prompt, recent, timezone_name="UTC"):
                raise AssertionError("An item query was routed as a note search")

        adapter = Adapter()
        prompts = [
            "What is on my calendar for tomorrow?",
            "Search my tasks for chemistry",
            "How are you today",
        ]
        turns = []
        for prompt in prompts:
            turn = ChatTurn.objects.create(user_text=prompt)
            process_chat_turn(turn, "America/New_York", adapter=adapter)
            turn.refresh_from_db()
            self.assertEqual(turn.status, ChatTurn.Status.COMPLETE)
            turns.append(turn)

        self.assertEqual(
            adapter.read_requests,
            [(prompt, "America/New_York") for prompt in prompts],
        )
        self.assertEqual(adapter.intents[0]["date_window"], "tomorrow")
        self.assertEqual(adapter.intents[0]["keywords"], [])
        self.assertEqual(adapter.intents[1]["keywords"], ["chemistry"])
        self.assertEqual(adapter.intents[2]["intent"], "unsupported")
        self.assertEqual(adapter.mutation_requests, [])
        self.assertIn("local notes, tasks, and reminders", turns[2].assistant_text)
        self.assertEqual(ChatAction.objects.count(), 0)
        self.assertEqual(Entry.objects.count(), 0)

    def test_calendar_date_query_routes_to_infer_and_retrieves_tomorrow_window(self):
        calendar_intent = {
            "intent": "query",
            "kind": "any",
            "date_window": "tomorrow",
            "task_state": "open",
            "reminder_state": "scheduled",
            "keywords": [],
            "clarifying_question": None,
        }
        adapter = MagicMock()
        adapter.infer.return_value = (calendar_intent, "qwen3:1.7b")
        turn = ChatTurn.objects.create(user_text="What is on my calendar for tomorrow?")
        with patch(
            "organizer.services.chat.retrieve_chat_records",
            return_value=[],
        ) as retrieve:
            process_chat_turn(turn, "America/New_York", adapter=adapter)

        adapter.infer.assert_called_once_with(
            "What is on my calendar for tomorrow?",
            [],
            "America/New_York",
        )
        adapter.infer_mutation.assert_not_called()
        adapter.infer_search_notes.assert_not_called()
        intent = retrieve.call_args.args[0]
        self.assertEqual(intent["kind"], "any")
        self.assertEqual(intent["date_window"], "tomorrow")
        self.assertEqual(intent["task_state"], "open")
        self.assertEqual(intent["reminder_state"], "scheduled")
        self.assertEqual(intent["keywords"], [])
        self.assertEqual(retrieve.call_args.kwargs["timezone_name"], "America/New_York")
        turn.refresh_from_db()
        self.assertEqual(turn.model_id, "qwen3:1.7b")
        self.assertEqual(turn.status, ChatTurn.Status.COMPLETE)

    def test_task_creation_phrase_routes_to_timezone_aware_confirmation(self):
        adapter = MagicMock()
        adapter.infer_mutation.return_value = (
            {
                "action_kind": "create_task",
                "body": "go shopping",
                "due_local": "2026-12-10T16:00",
            },
            "test-model",
        )
        turn = ChatTurn.objects.create(
            user_text="I have to go shopping tomorrow at 4 p.m."
        )
        frozen_now = datetime(2026, 12, 9, 12, 0, tzinfo=datetime_timezone.utc)
        with patch("organizer.services.chat.timezone.now", return_value=frozen_now):
            process_chat_turn(turn, "America/Los_Angeles", adapter=adapter)

        adapter.infer_mutation.assert_called_once_with(
            "I have to go shopping tomorrow at 4 p.m.",
            [],
            "America/Los_Angeles",
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertIn("Create task: go shopping", action.preview)
        self.assertIn("Due: 2026-12-10 04:00 PM (America/Los_Angeles)", action.preview)
        self.assertEqual(Entry.objects.count(), 0)

    def test_mutation_prompts_with_mid_sentence_list_route_to_mutation_adapter(self):
        prompts = [
            "Create a list for my biology notes",
            "Create a list for math tasks",
            "Add a list for school reminders",
        ]
        for index, prompt in enumerate(prompts, start=1):
            adapter = MagicMock()
            adapter.infer_mutation.return_value = (
                {"action_kind": "create_list", "list_name": f"List {index}"},
                "test-model",
            )
            turn = ChatTurn.objects.create(user_text=prompt)
            process_chat_turn(turn, "UTC", adapter=adapter)
            adapter.infer_mutation.assert_called_once_with(prompt, [], "UTC")
            adapter.infer.assert_not_called()
            adapter.infer_search_notes.assert_not_called()
            ChatTurn.objects.all().delete()

        polite_read_adapter = MagicMock()
        polite_read_adapter.infer.return_value = (
            {
                "intent": "query",
                "kind": "task",
                "date_window": "all",
                "task_state": "open",
                "reminder_state": None,
                "keywords": [],
                "clarifying_question": None,
            },
            "test-model",
        )
        read_turn = ChatTurn.objects.create(user_text="Please list my tasks")
        process_chat_turn(read_turn, "UTC", adapter=polite_read_adapter)
        polite_read_adapter.infer.assert_called_once_with("Please list my tasks", [], "UTC")
        polite_read_adapter.infer_mutation.assert_not_called()

    def test_story7_note_creation_verbs_route_to_mutation_adapter(self):
        prompts = [
            "Save this note: review chapter 3",
            "Keep a note about office hours",
            "Make a note of the midterm date",
            "Start a note for biology",
            "Capture this study note: mitosis phases",
            "Store these notes: lab safety rules",
            "Write a note about homework",
            "Record a note about chemistry",
        ]
        for prompt in prompts:
            adapter = MagicMock()
            adapter.infer_mutation.return_value = (
                {"action_kind": "create_note", "body": prompt},
                "test-model",
            )
            turn = ChatTurn.objects.create(user_text=prompt)
            process_chat_turn(turn, "UTC", adapter=adapter)
            adapter.infer_mutation.assert_called_once_with(prompt, [], "UTC")
            adapter.infer.assert_not_called()
            adapter.infer_search_notes.assert_not_called()
            ChatTurn.objects.all().delete()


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
        response = self.client.get(reverse("organizer:chat"))
        self.assertContains(response, "1.")
        self.assertContains(response, "Study biology")
        self.assertContains(response, "Study chemistry")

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

    def test_create_note_waits_for_exact_confirmation(self):
        command = {
            "action_kind": "create_note",
            "body": "Biology lecture notes",
        }
        turn = ChatTurn.objects.create(user_text="Create a note about biology")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertIn("Biology lecture notes", action.preview)
        self.assertFalse(Entry.objects.exists())

        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        note = Entry.objects.get()
        self.assertEqual(note.kind, Entry.Kind.NOTE)
        self.assertEqual(note.body, "Biology lecture notes")

    def test_incomplete_note_request_asks_for_detail_without_creating_note(self):
        turn = ChatTurn.objects.create(user_text="Create a note")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({"action_kind": "create_note"}),
        )
        action = ChatAction.objects.get(source_turn=turn)
        turn.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.NEEDS_CLARIFICATION)
        self.assertIn("What should the note say?", turn.assistant_text)
        self.assertFalse(Entry.objects.exists())

    def test_incomplete_course_tag_request_asks_for_detail_without_creating_tag(self):
        turn = ChatTurn.objects.create(
            user_text="Create a course-specific tag for my biology note"
        )
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "create_and_apply_course_tag",
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        turn.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.NEEDS_CLARIFICATION)
        self.assertIn("What course-specific tag should I use?", turn.assistant_text)
        self.assertFalse(Tag.objects.filter(scope=Tag.Scope.COURSE).exists())
        self.assertEqual(turn.status, ChatTurn.Status.COMPLETE)

    def test_note_search_is_bounded_and_only_returns_saved_notes(self):
        matching = Entry.objects.create(body="Biology lecture notes", kind=Entry.Kind.NOTE)
        Entry.objects.create(body="History lecture notes", kind=Entry.Kind.NOTE)
        Entry.objects.create(body="Biology lab task", kind=Entry.Kind.TASK)
        adapter = MagicMock()
        adapter.infer_search_notes.return_value = (
            {"intent": "search_notes", "phrase": "biology"},
            "test-model",
        )
        turn = ChatTurn.objects.create(user_text="Search notes for biology")
        process_chat_turn(turn, "UTC", adapter=adapter)
        turn.refresh_from_db()
        self.assertIn(matching.body, turn.assistant_text)
        self.assertNotIn("History lecture notes", turn.assistant_text)
        self.assertNotIn("Biology lab task", turn.assistant_text)
        self.assertFalse(ChatAction.objects.exists())

    def test_note_search_with_no_match_reports_none_and_does_not_mutate(self):
        adapter = MagicMock()
        adapter.infer_search_notes.return_value = (
            {"intent": "search_notes", "phrase": "biology"},
            "test-model",
        )
        turn = ChatTurn.objects.create(user_text="Find notes about biology")
        process_chat_turn(turn, "UTC", adapter=adapter)
        turn.refresh_from_db()
        self.assertIn("couldn’t find any saved notes", turn.assistant_text)
        self.assertFalse(Entry.objects.exists())
        self.assertFalse(ChatAction.objects.exists())

    def test_note_search_phrasings_route_to_note_search(self):
        matching = Entry.objects.create(body="Genetics lecture notes", kind=Entry.Kind.NOTE)
        adapter = MagicMock()
        adapter.infer_search_notes.return_value = (
            {"intent": "search_notes", "phrase": "genetics"},
            "test-model",
        )
        turn = ChatTurn.objects.create(
            user_text="Show me notes that mention genetics"
        )

        process_chat_turn(turn, "UTC", adapter=adapter)

        turn.refresh_from_db()
        adapter.infer_search_notes.assert_called_once()
        adapter.infer.assert_not_called()
        self.assertIn(matching.body, turn.assistant_text)

    def test_predefined_tag_confirmation_adds_tag_without_replacing_existing_tags(self):
        entry = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        existing = Tag.objects.get(slug="deadline")
        requested = Tag.objects.get(slug="exam")
        entry.tags.add(existing)
        command = {
            "action_kind": "apply_predefined_tag",
            "tag_slug": requested.slug,
            "target_kind": "note",
            "target_keywords": ["biology"],
        }
        turn = ChatTurn.objects.create(user_text="Apply the exam tag to my biology note")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertSetEqual(set(entry.tags.all()), {existing})

        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        entry.refresh_from_db()
        self.assertSetEqual(set(entry.tags.all()), {existing, requested})

    def test_unknown_predefined_tag_fails_without_mutating_entry(self):
        entry = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        turn = ChatTurn.objects.create(user_text="Apply an unknown tag to biology")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "apply_predefined_tag",
                "tag_slug": "not-in-catalog",
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.FAILED)
        self.assertFalse(entry.tags.exists())

    def test_course_tag_collision_does_not_reclassify_or_apply_predefined_tag(self):
        entry = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        predefined = Tag.objects.get(slug="exam")
        command = {
            "action_kind": "create_and_apply_course_tag",
            "tag_name": "Exam for Biology",
            "tag_slug": "exam",
            "course_tag": True,
            "target_kind": "note",
            "target_keywords": ["biology"],
        }
        turn = ChatTurn.objects.create(user_text="Create a course tag for my biology note")
        process_chat_turn(turn, "UTC", adapter=self.mutation_adapter(command))
        action = ChatAction.objects.get(source_turn=turn)
        predefined.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.FAILED)
        self.assertEqual(predefined.scope, Tag.Scope.PREDEFINED)
        self.assertFalse(entry.tags.exists())

    def test_course_tag_is_created_only_after_confirmation_and_keeps_existing_tags(self):
        entry = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        existing = Tag.objects.get(slug="deadline")
        entry.tags.add(existing)
        turn = ChatTurn.objects.create(user_text="Apply course tag BIO 101 to biology")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "create_and_apply_course_tag",
                "tag_name": "BIO 101",
                "tag_slug": "bio-101",
                "course_tag": True,
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertFalse(Tag.objects.filter(slug="bio-101").exists())

        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        course_tag = Tag.objects.get(slug="bio-101")
        entry.refresh_from_db()
        self.assertEqual(course_tag.scope, Tag.Scope.COURSE)
        self.assertSetEqual(set(entry.tags.all()), {existing, course_tag})

    def test_list_creation_and_membership_changes_require_confirmation(self):
        create_turn = ChatTurn.objects.create(user_text="Create a list called Semester")
        process_chat_turn(
            create_turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "create_list",
                "list_name": "Semester",
            }),
        )
        create_action = ChatAction.objects.get(source_turn=create_turn)
        self.assertEqual(create_action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertFalse(OrganizerList.objects.exists())
        self.client.post(
            reverse("organizer:chat-action-confirm", args=[create_action.id])
        )
        organizer_list = OrganizerList.objects.get(name="Semester")
        duplicate_turn = ChatTurn.objects.create(user_text="Create a list called semester")
        process_chat_turn(
            duplicate_turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "create_list",
                "list_name": "semester",
            }),
        )
        duplicate_action = ChatAction.objects.get(source_turn=duplicate_turn)
        duplicate_turn.refresh_from_db()
        self.assertEqual(
            duplicate_action.status, ChatAction.Status.NEEDS_CLARIFICATION
        )
        self.assertIn("What different name would you like to use?", duplicate_turn.assistant_text)
        self.assertEqual(OrganizerList.objects.count(), 1)

        entry = Entry.objects.create(body="Biology notes", kind=Entry.Kind.NOTE)
        existing_list = OrganizerList.objects.create(name="Other")
        entry.organizer_list = existing_list
        entry.save(update_fields=["organizer_list"])
        assign_turn = ChatTurn.objects.create(user_text="Add my biology notes to Semester")
        process_chat_turn(
            assign_turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "assign_list",
                "list_name": "Semester",
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        assign_action = ChatAction.objects.get(source_turn=assign_turn)
        self.assertEqual(assign_action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertEqual(entry.organizer_list_id, existing_list.pk)
        self.client.post(
            reverse("organizer:chat-action-confirm", args=[assign_action.id])
        )
        entry.refresh_from_db()
        self.assertEqual(entry.organizer_list, organizer_list)

        remove_turn = ChatTurn.objects.create(user_text="Remove biology notes from Semester")
        process_chat_turn(
            remove_turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "remove_list",
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        remove_action = ChatAction.objects.get(source_turn=remove_turn)
        self.assertEqual(remove_action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.client.post(
            reverse("organizer:chat-action-confirm", args=[remove_action.id])
        )
        entry.refresh_from_db()
        self.assertIsNone(entry.organizer_list_id)

    def test_ambiguous_tag_target_requires_selection_then_confirmation(self):
        first = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        second = Entry.objects.create(body="Biology lecture notes", kind=Entry.Kind.NOTE)
        turn = ChatTurn.objects.create(user_text="Apply the exam tag to biology notes")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "apply_predefined_tag",
                "tag_slug": "exam",
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_SELECTION)
        self.assertFalse(first.tags.exists())
        self.assertFalse(second.tags.exists())
        selected_id = action.candidate_entry_ids[0]

        self.client.post(
            reverse("organizer:chat-action-select", args=[action.id]),
            {"option": "1"},
        )
        action.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.assertFalse(first.tags.exists())
        self.assertFalse(second.tags.exists())
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        first.refresh_from_db()
        second.refresh_from_db()
        selected = Entry.objects.get(pk=selected_id)
        other = Entry.objects.exclude(pk=selected_id).get()
        self.assertTrue(selected.tags.filter(slug="exam").exists())
        self.assertFalse(other.tags.exists())

    def test_ambiguous_list_target_requires_selection_then_confirmation(self):
        first = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        second = Entry.objects.create(body="Biology lecture notes", kind=Entry.Kind.NOTE)
        organizer_list = OrganizerList.objects.create(name="Biology")
        turn = ChatTurn.objects.create(user_text="Add biology notes to the Biology list")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "assign_list",
                "list_name": organizer_list.name,
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_SELECTION)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertIsNone(first.organizer_list_id)
        self.assertIsNone(second.organizer_list_id)

        selected_id = action.candidate_entry_ids[0]
        self.client.post(
            reverse("organizer:chat-action-select", args=[action.id]),
            {"option": "1"},
        )
        action.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        selected = Entry.objects.get(pk=selected_id)
        other = Entry.objects.exclude(pk=selected_id).get()
        self.assertEqual(selected.organizer_list, organizer_list)
        self.assertIsNone(other.organizer_list_id)

    def test_stale_list_membership_prevents_confirmation(self):
        original_list = OrganizerList.objects.create(name="Current")
        requested_list = OrganizerList.objects.create(name="Requested")
        entry = Entry.objects.create(
            body="Biology notes",
            kind=Entry.Kind.NOTE,
            organizer_list=original_list,
        )
        turn = ChatTurn.objects.create(user_text="Move biology notes to Requested")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "assign_list",
                "list_name": requested_list.name,
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_CONFIRMATION)

        entry.organizer_list = None
        entry.save(update_fields=["organizer_list"])
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))

        action.refresh_from_db()
        entry.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.FAILED)
        self.assertIsNone(entry.organizer_list_id)

    def test_stale_tag_membership_prevents_confirmation(self):
        entry = Entry.objects.create(body="Biology lab report", kind=Entry.Kind.NOTE)
        turn = ChatTurn.objects.create(user_text="Apply the exam tag to biology")
        process_chat_turn(
            turn,
            "UTC",
            adapter=self.mutation_adapter({
                "action_kind": "apply_predefined_tag",
                "tag_slug": "exam",
                "target_kind": "note",
                "target_keywords": ["biology"],
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        entry.tags.add(Tag.objects.get(slug="deadline"))

        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        action.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.FAILED)
        self.assertFalse(entry.tags.filter(slug="exam").exists())
        self.assertTrue(entry.tags.filter(slug="deadline").exists())

    def test_invalid_organization_output_performs_no_write(self):
        class InvalidAdapter:
            def infer_mutation(self, current_message, recent, timezone_name="UTC"):
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)

        turn = ChatTurn.objects.create(user_text="Create a note about biology")
        process_chat_turn(turn, "UTC", adapter=InvalidAdapter())
        turn.refresh_from_db()
        self.assertEqual(turn.status, ChatTurn.Status.FAILED)
        self.assertFalse(Entry.objects.exists())
        self.assertFalse(OrganizerList.objects.exists())
        self.assertEqual(Tag.objects.filter(scope=Tag.Scope.COURSE).count(), 0)

    def test_invalid_unhashable_mutation_fields_fail_closed(self):
        with self.assertRaises(ChatServiceError):
            validate_mutation_command({
                "action_kind": "apply_predefined_tag",
                "target_kind": ["note"],
                "tag_slug": "exam",
            })
        with self.assertRaises(ChatServiceError):
            validate_mutation_command({
                "action_kind": "assign_list",
                "membership": ["assign"],
            })


class ChatBenchmarkTests(TestCase):
    def test_story7_benchmark_set_has_100_valid_prompts_for_each_capability(self):
        project_root = Path(__file__).resolve().parents[2]
        prompt_path = (
            project_root
            / "_bmad-output"
            / "epic-student-notes-todos"
            / "tickets"
            / "story-7-benchmark-prompts.json"
        )
        prompts = json.loads(prompt_path.read_text(encoding="utf-8"))
        self.assertEqual(len(prompts), 100)
        self.assertEqual(len({item["prompt"] for item in prompts}), 100)
        capabilities = set()
        for item in prompts:
            expected = item["expected"]
            if "action_kind" in expected:
                validate_mutation_command(expected)
                capabilities.add(expected["action_kind"])
            else:
                validate_search_notes(expected)
                capabilities.add(expected["intent"])
        self.assertSetEqual(
            capabilities,
            {
                "create_note",
                "search_notes",
                "apply_predefined_tag",
                "create_and_apply_course_tag",
                "create_list",
                "assign_list",
                "remove_list",
            },
        )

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

    def test_benchmark_includes_note_search_in_answer_latency(self):
        expected = {"intent": "search_notes", "phrase": "biology"}
        prompts = [
            {"prompt": "Find notes about biology", "expected": expected}
            for _ in range(100)
        ]
        fake_adapter = MagicMock()
        fake_adapter.base_url = "http://127.0.0.1:11434"
        fake_adapter.model_id = "test-model"
        fake_adapter.runtime_available.return_value = True
        fake_adapter.infer_search_notes.return_value = (expected, "test-model")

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
            ), patch(
                "organizer.management.commands.benchmark_chat.search_saved_notes",
                return_value=([], False),
            ) as search:
                call_command(
                    "benchmark_chat",
                    prompts=str(prompt_path),
                    device="test laptop",
                    output=str(report_path),
                )
            search.assert_called()
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["parsing_pass_count"], 100)
            self.assertEqual(len(report["latency_seconds"]), 100)
            self.assertIsNotNone(report["median_answer_seconds"])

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
