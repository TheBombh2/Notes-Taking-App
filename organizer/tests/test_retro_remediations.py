import json
from datetime import datetime, timedelta, timezone as datetime_timezone
from pathlib import Path
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from django.db import DatabaseError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from organizer.forms import EntryEditForm
from organizer.models import ChatAction, ChatTurn, Entry, OrganizerList, ReminderSchedule, Tag
from organizer.queries import retrieve_chat_records
from organizer.services.chat import (
    ChatServiceError,
    format_action_preview,
    process_chat_turn,
    resolve_action_candidates,
    route_chat_request,
    validate_mutation_command,
)
from organizer.services.dispatch import _deliver
from organizer.services.reminders import reconcile_schedule


class StubMutationAdapter:
    def __init__(self, payload):
        self.payload = payload

    def infer_mutation(self, user_text, recent_turns, timezone_name):
        return validate_mutation_command(self.payload), "qwen3:1.7b"


class RetroRemediationTests(TestCase):
    def test_candidate_selection_by_pk_prevents_index_shift_after_deletion(self):
        first = Entry.objects.create(body="Submit physics lab 1", kind=Entry.Kind.TASK)
        second = Entry.objects.create(body="Submit physics lab 2", kind=Entry.Kind.TASK)
        turn = ChatTurn.objects.create(user_text="Complete physics lab")
        process_chat_turn(
            turn,
            "UTC",
            adapter=StubMutationAdapter({
                "action_kind": "complete_task",
                "target_kind": "task",
                "target_keywords": ["physics"],
                "explicit_complete": True,
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.status, ChatAction.Status.AWAITING_SELECTION)

        # Delete the first candidate in candidate_entry_ids before selecting the remaining one
        deleted_pk = action.candidate_entry_ids[0]
        remaining_pk = action.candidate_entry_ids[1]
        Entry.objects.filter(pk=deleted_pk).delete()

        # Chat page renders remaining candidate with value=remaining_pk
        page = self.client.get(reverse("organizer:chat"))
        self.assertContains(page, f'name="candidate_id"')
        self.assertContains(page, f'value="{remaining_pk}"')

        self.client.post(
            reverse("organizer:chat-action-select", args=[action.id]),
            {"candidate_id": str(remaining_pk)},
        )
        action.refresh_from_db()
        remaining = Entry.objects.get(pk=remaining_pk)
        self.assertEqual(action.status, ChatAction.Status.APPLIED)
        self.assertEqual(action.target_entry_id, remaining_pk)
        self.assertIsNotNone(action.target_snapshot)
        self.assertIsNotNone(remaining.completed_at)

    def test_empty_target_keywords_never_auto_completes_sole_task(self):
        sole = Entry.objects.create(body="Write history essay", kind=Entry.Kind.TASK)
        self.assertEqual(
            resolve_action_candidates({
                "action_kind": "complete_task",
                "target_kind": "task",
                "target_keywords": [],
            }),
            [],
        )
        turn = ChatTurn.objects.create(user_text="Complete it")
        process_chat_turn(
            turn,
            "UTC",
            adapter=StubMutationAdapter({
                "action_kind": "complete_task",
                "target_kind": "task",
                "target_keywords": [],
                "explicit_complete": True,
            }),
        )
        sole.refresh_from_db()
        self.assertIsNone(sole.completed_at)

    def test_retrieve_chat_records_includes_missed_reminders_for_scheduled_state(self):
        entry = Entry.objects.create(body="Dentist checkup", kind=Entry.Kind.REMINDER)
        reconcile_schedule(entry, timezone.now() - timedelta(minutes=2), 900)
        entry.reminder_schedule.refresh_from_db()
        self.assertEqual(entry.reminder_schedule.state, ReminderSchedule.State.MISSED)

        records = retrieve_chat_records({
            "intent": "query",
            "kind": "reminder",
            "date_window": "all",
            "task_state": "all",
            "reminder_state": "scheduled",
            "keywords": [],
        })
        self.assertEqual([r.pk for r in records], [entry.pk])

    def test_malformed_timezone_and_unexpected_error_do_not_leave_turn_pending(self):
        preview = format_action_preview(
            "create_task",
            {"action_kind": "create_task", "body": "Buy notebook", "due_local": "2026-12-10T10:00"},
            timezone_name="Not/A_Zone",
        )
        self.assertIn("Buy notebook", preview)

        class CrashingAdapter:
            def infer(self, user_text, recent_turns, timezone_name):
                raise RuntimeError("boom")

        turn = ChatTurn.objects.create(user_text="What tasks do I have?")
        result = process_chat_turn(turn, "Not/A_Zone", adapter=CrashingAdapter())
        self.assertEqual(result.status, ChatTurn.Status.FAILED)
        self.assertEqual(result.failure_code, ChatTurn.FailureCode.INFERENCE_INTERRUPTED)

    def test_confirm_uses_previewed_timezone_and_rejects_unparseable_due_local(self):
        turn = ChatTurn.objects.create(user_text="Add task read chapter 5 at 2026-12-10 09:00")
        process_chat_turn(
            turn,
            "America/New_York",
            adapter=StubMutationAdapter({
                "action_kind": "create_task",
                "body": "Read chapter 5",
                "due_local": "2026-12-10T09:00",
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.assertEqual(action.payload.get("timezone_name"), "America/New_York")

        # Change browser cookie before confirming
        self.client.cookies["device_timezone"] = "Asia/Tokyo"
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        created = Entry.objects.get(body="Read chapter 5")
        expected_utc = datetime(2026, 12, 10, 9, 0, tzinfo=ZoneInfo("America/New_York")).astimezone(datetime_timezone.utc)
        self.assertEqual(created.due_at, expected_utc)

        # Unparseable due_local must fail instead of silently saving due_at=None
        bad_turn = ChatTurn.objects.create(
            user_text="Add task bad time",
            assistant_text="Review",
            status=ChatTurn.Status.COMPLETE,
            completed_at=timezone.now(),
        )
        bad_action = ChatAction.objects.create(
            source_turn=bad_turn,
            action_kind="create_task",
            payload={"action_kind": "create_task", "body": "Bad due", "due_local": "not-a-date", "timezone_name": "UTC"},
            status=ChatAction.Status.AWAITING_CONFIRMATION,
            preview="Create task: Bad due",
        )
        self.client.post(reverse("organizer:chat-action-confirm", args=[bad_action.id]))
        bad_action.refresh_from_db()
        self.assertEqual(bad_action.status, ChatAction.Status.FAILED)
        self.assertFalse(Entry.objects.filter(body="Bad due").exists())

    def test_edit_reminder_body_only_preserves_cancelled_and_happy_path_updates_schedule(self):
        cancelled = Entry.objects.create(body="Old clinic visit", kind=Entry.Kind.REMINDER)
        reconcile_schedule(cancelled, timezone.now() + timedelta(days=2), 900)
        reconcile_schedule(cancelled)  # cancel schedule
        cancelled.reminder_schedule.refresh_from_db()
        self.assertEqual(cancelled.reminder_schedule.state, ReminderSchedule.State.CANCELLED)

        turn = ChatTurn.objects.create(user_text="Edit reminder old clinic visit to clinic checkup")
        process_chat_turn(
            turn,
            "UTC",
            adapter=StubMutationAdapter({
                "action_kind": "edit_reminder",
                "target_kind": "reminder",
                "target_keywords": ["clinic"],
                "change_body": "Clinic checkup",
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        cancelled.refresh_from_db()
        cancelled.reminder_schedule.refresh_from_db()
        self.assertEqual(cancelled.body, "Clinic checkup")
        self.assertEqual(cancelled.reminder_schedule.state, ReminderSchedule.State.CANCELLED)

        # Happy path: updating appointment and lead reschedules cleanly
        active = Entry.objects.create(body="Advisor meeting", kind=Entry.Kind.REMINDER)
        reconcile_schedule(active, timezone.now() + timedelta(days=2), 900)
        turn2 = ChatTurn.objects.create(user_text="Change advisor meeting reminder to 2027-01-15 14:00")
        process_chat_turn(
            turn2,
            "UTC",
            adapter=StubMutationAdapter({
                "action_kind": "edit_reminder",
                "target_kind": "reminder",
                "target_keywords": ["advisor"],
                "change_body": "Advisor sync",
                "appointment_local": "2027-01-15T14:00",
                "lead_seconds": 1800,
            }),
        )
        action2 = ChatAction.objects.get(source_turn=turn2)
        self.client.post(reverse("organizer:chat-action-confirm", args=[action2.id]))
        active.refresh_from_db()
        active.reminder_schedule.refresh_from_db()
        self.assertEqual(active.body, "Advisor sync")
        self.assertEqual(active.reminder_schedule.lead_seconds, 1800)
        self.assertEqual(active.reminder_schedule.state, ReminderSchedule.State.PENDING)

    def test_clear_chat_blocked_during_pending_and_cancel_and_confirm_idempotency(self):
        pending_turn = ChatTurn.objects.create(user_text="Still thinking")
        self.client.post(reverse("organizer:chat-clear"))
        self.assertTrue(ChatTurn.objects.filter(pk=pending_turn.pk).exists())
        pending_turn.status = ChatTurn.Status.COMPLETE
        pending_turn.assistant_text = "Done"
        pending_turn.completed_at = timezone.now()
        pending_turn.save(update_fields=["status", "assistant_text", "completed_at"])

        # Cancel prevents subsequent confirm
        turn = ChatTurn.objects.create(user_text="Create note cancel me")
        process_chat_turn(
            turn,
            "UTC",
            adapter=StubMutationAdapter({"action_kind": "create_note", "body": "Cancel me"}),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.client.post(reverse("organizer:chat-action-cancel", args=[action.id]))
        action.refresh_from_db()
        self.assertEqual(action.status, ChatAction.Status.CANCELLED)
        self.assertIsNotNone(action.completed_at)
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        self.assertFalse(Entry.objects.filter(body="Cancel me").exists())

        # Double confirm creates only one entry
        turn2 = ChatTurn.objects.create(user_text="Create task once")
        process_chat_turn(
            turn2,
            "UTC",
            adapter=StubMutationAdapter({"action_kind": "create_task", "body": "Only once"}),
        )
        action2 = ChatAction.objects.get(source_turn=turn2)
        self.client.post(reverse("organizer:chat-action-confirm", args=[action2.id]))
        self.client.post(reverse("organizer:chat-action-confirm", args=[action2.id]))
        self.assertEqual(Entry.objects.filter(body="Only once").count(), 1)

    def test_dispatch_deliver_handles_deleted_schedule_without_crashing(self):
        _deliver(schedule_id=999999)

    def test_capture_error_responses_include_tag_form_and_survive_db_outage(self):
        bad = self.client.post(reverse("organizer:capture"), {"body": "   ", "kind": "note"})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("tag_form", bad.context)

        with patch("organizer.views.Entry.objects.create", side_effect=DatabaseError("locked")):
            outage = self.client.post(reverse("organizer:capture"), {"body": "Keep draft", "kind": "note"})
        self.assertEqual(outage.status_code, 503)
        self.assertIn("tag_form", outage.context)

    def test_cross_kind_has_change_and_remove_list_mismatch_and_ambiguous_dst_form(self):
        with self.assertRaises(ChatServiceError):
            validate_mutation_command({
                "action_kind": "edit_task",
                "target_keywords": ["essay"],
                "lead_seconds": 600,
            })
        with self.assertRaises(ChatServiceError):
            validate_mutation_command({
                "action_kind": "edit_reminder",
                "target_keywords": ["dentist"],
                "clear_due": True,
            })

        personal = OrganizerList.objects.create(name="Personal")
        entry = Entry.objects.create(body="Essay outline", kind=Entry.Kind.NOTE, organizer_list=personal)
        self.assertIsNone(
            format_action_preview(
                "remove_list",
                {"action_kind": "remove_list", "list_name": "School", "target_keywords": ["essay"]},
                target=entry,
            )
        )

        task = Entry.objects.create(body="Ambiguous task", kind=Entry.Kind.TASK)
        form = EntryEditForm(
            data={
                "body": "Ambiguous task",
                "kind": Entry.Kind.TASK,
                "due_local": "2026-11-01T01:30",
                "timezone_name": "America/New_York",
            },
            instance=task,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("due_local", form.errors)

    def test_course_tag_works_in_inbox_filter_and_edit_and_delete_entry_succeeds(self):
        note = Entry.objects.create(body="Cell mitosis diagram", kind=Entry.Kind.NOTE)
        turn = ChatTurn.objects.create(user_text="Tag cell mitosis diagram with course tag BIO 101")
        process_chat_turn(
            turn,
            "UTC",
            adapter=StubMutationAdapter({
                "action_kind": "create_and_apply_course_tag",
                "target_kind": "note",
                "target_keywords": ["mitosis"],
                "tag_name": "BIO 101",
                "course_tag": True,
            }),
        )
        action = ChatAction.objects.get(source_turn=turn)
        self.client.post(reverse("organizer:chat-action-confirm", args=[action.id]))
        course_tag = Tag.objects.get(slug="bio-101", scope=Tag.Scope.COURSE)

        inbox = self.client.get(reverse("organizer:inbox"), {"tags": ["bio-101"]})
        self.assertEqual(inbox.status_code, 200)
        self.assertFalse(inbox.context["tag_form"].errors)
        self.assertEqual([e.pk for e in inbox.context["entries"]], [note.pk])

        edit_resp = self.client.post(
            reverse("organizer:edit", args=[note.pk]),
            {"body": "Cell mitosis diagram updated", "kind": Entry.Kind.NOTE, "tags": [str(course_tag.pk)]},
        )
        self.assertEqual(edit_resp.status_code, 302)
        note.refresh_from_db()
        self.assertTrue(note.tags.filter(pk=course_tag.pk).exists())

        # Successful chat delete_entry confirmation
        del_turn = ChatTurn.objects.create(user_text="Delete cell mitosis diagram")
        process_chat_turn(
            del_turn,
            "UTC",
            adapter=StubMutationAdapter({
                "action_kind": "delete_entry",
                "target_kind": "note",
                "target_keywords": ["mitosis"],
            }),
        )
        del_action = ChatAction.objects.get(source_turn=del_turn)
        self.client.post(reverse("organizer:chat-action-confirm", args=[del_action.id]))
        self.assertFalse(Entry.objects.filter(pk=note.pk).exists())

        # Successful organizer:delete endpoint
        other = Entry.objects.create(body="Temp item", kind=Entry.Kind.NOTE)
        resp = self.client.post(reverse("organizer:delete", args=[other.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Entry.objects.filter(pk=other.pk).exists())

    def test_benchmark_prompt_sets_match_production_router(self):
        tickets_dir = Path("_bmad-output/epic-student-notes-todos/tickets")
        for filename in ("story-5-benchmark-prompts.json", "story-7-benchmark-prompts.json"):
            prompts = json.loads((tickets_dir / filename).read_text(encoding="utf-8"))
            for idx, item in enumerate(prompts, start=1):
                expected = item["expected"]
                want = (
                    "mutation"
                    if "action_kind" in expected
                    else ("search_notes" if expected.get("intent") == "search_notes" else "query")
                )
                self.assertEqual(
                    route_chat_request(item["prompt"]),
                    want,
                    f"{filename} prompt #{idx} misrouted: {item['prompt']}",
                )
