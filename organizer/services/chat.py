import json
import re
import urllib.error
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import transaction
from django.utils import timezone

from organizer.models import ChatAction, ChatTurn, Entry, OrganizerList, ReminderSchedule, Tag
from organizer.queries import retrieve_chat_records, search_saved_notes
from organizer.services.reminders import reconcile_schedule


OLLAMA_URL = "http://127.0.0.1:11434"
MODEL_ID = "qwen3:1.7b"
REQUEST_TIMEOUT_SECONDS = 90
PENDING_TURN_GRACE_SECONDS = 15

INTENT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "intent", "kind", "date_window", "task_state", "reminder_state",
        "keywords", "clarifying_question",
    ],
    "properties": {
        "intent": {"type": "string", "enum": ["query", "clarify", "unsupported"]},
        "kind": {"type": "string", "enum": ["task", "reminder", "any"]},
        "date_window": {
            "type": "string",
            "enum": ["today", "tomorrow", "this_week", "next_week", "overdue", "upcoming", "all"],
        },
        "task_state": {"type": ["string", "null"], "enum": ["open", "completed", "all", None]},
        "reminder_state": {
            "type": ["string", "null"],
            "enum": ["scheduled", "missed", "cancelled", "all", None],
        },
        "keywords": {
            "type": "array",
            "maxItems": 5,
            "items": {"type": "string", "maxLength": 80},
        },
        "clarifying_question": {"type": ["string", "null"], "maxLength": 300},
    },
}


class ChatServiceError(Exception):
    def __init__(self, failure_code):
        super().__init__(failure_code)
        self.failure_code = failure_code


def validate_intent(value):
    if not isinstance(value, dict) or set(value) != set(INTENT_SCHEMA["required"]):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    intent = value["intent"]
    kind = value["kind"]
    date_window = value["date_window"]
    task_state = value["task_state"]
    reminder_state = value["reminder_state"]
    keywords = value["keywords"]
    question = value["clarifying_question"]

    if not isinstance(intent, str) or intent not in {"query", "clarify", "unsupported"}:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if not isinstance(kind, str) or kind not in {"task", "reminder", "any"}:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if not isinstance(date_window, str) or date_window not in {
        "today", "tomorrow", "this_week", "next_week", "overdue", "upcoming", "all"
    }:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if (
        task_state is not None and not isinstance(task_state, str)
    ) or (
        reminder_state is not None and not isinstance(reminder_state, str)
    ):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if not isinstance(keywords, list) or len(keywords) > 5:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if any(not isinstance(keyword, str) or not keyword or len(keyword) > 80 for keyword in keywords):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if question is not None and (not isinstance(question, str) or len(question) > 300):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)

    if intent == "query":
        if kind == "task":
            if task_state not in {"open", "completed", "all"} or reminder_state is not None:
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        elif kind == "reminder":
            if reminder_state not in {"scheduled", "missed", "cancelled", "all"} or task_state is not None:
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        else:
            if task_state not in {"open", "completed", "all"}:
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
            if reminder_state not in {"scheduled", "missed", "cancelled", "all"}:
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    else:
        if kind != "any" or date_window != "all" or task_state is not None or reminder_state is not None or keywords:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        if intent == "clarify" and (not isinstance(question, str) or not question.strip()):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        if intent == "unsupported" and question is not None:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    return value


MUTATION_ACTIONS = {
    "create_task", "create_reminder", "edit_task", "edit_reminder",
    "complete_task", "cancel_reminder", "delete_entry",
    "create_note", "apply_predefined_tag", "create_and_apply_course_tag",
    "create_list", "assign_list", "remove_list",
}
MUTATION_FIELDS = {
    "action_kind", "body", "change_body", "target_kind", "target_keywords",
    "due_local", "appointment_local", "lead_seconds", "clear_due",
    "explicit_complete", "tag_slug", "tag_name", "course_tag",
    "list_name", "membership",
}

MUTATION_COMMAND_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["action_kind"],
    "properties": {
        "action_kind": {"type": "string", "enum": sorted(MUTATION_ACTIONS)},
        "body": {"type": ["string", "null"], "maxLength": 2000},
        "change_body": {"type": ["string", "null"], "maxLength": 2000},
        "target_kind": {"type": ["string", "null"], "enum": ["task", "reminder", "note", "entry", "any", None]},
        "target_keywords": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 80}},
        "due_local": {"type": ["string", "null"], "maxLength": 100},
        "appointment_local": {"type": ["string", "null"], "maxLength": 100},
        "lead_seconds": {"type": ["integer", "null"], "minimum": 300, "maximum": 2592000},
        "clear_due": {"type": "boolean"},
        "explicit_complete": {"type": "boolean"},
        "tag_slug": {"type": ["string", "null"], "maxLength": 50},
        "tag_name": {"type": ["string", "null"], "maxLength": 80},
        "course_tag": {"type": "boolean"},
        "list_name": {"type": ["string", "null"], "maxLength": 100},
        "membership": {"type": ["string", "null"], "enum": ["assign", "remove", None]},
    },
}


def validate_mutation_command(value):
    """Validate and canonicalize the model's one closed mutation command."""
    if not isinstance(value, dict):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    unknown = set(value) - MUTATION_FIELDS
    if unknown:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    action_kind = value.get("action_kind")
    if not isinstance(action_kind, str) or action_kind not in MUTATION_ACTIONS:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)

    canonical = {"action_kind": action_kind}
    body = value.get("body")
    change_body = value.get("change_body")
    if body is not None:
        if not isinstance(body, str) or len(body) > 2000:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        if body.strip():
            canonical["body"] = body.strip()
        elif action_kind != "create_note":
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if change_body is not None:
        if not isinstance(change_body, str) or not change_body.strip() or len(change_body) > 2000:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        canonical["change_body"] = change_body.strip()

    target_kind = value.get("target_kind")
    if target_kind is not None:
        if not isinstance(target_kind, str) or target_kind not in {
            "task", "reminder", "note", "entry", "any"
        }:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        canonical["target_kind"] = target_kind
    target_keywords = value.get("target_keywords", [])
    if not isinstance(target_keywords, list) or len(target_keywords) > 5:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if any(not isinstance(keyword, str) or not keyword.strip() or len(keyword) > 80
           for keyword in target_keywords):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    canonical["target_keywords"] = [keyword.strip() for keyword in target_keywords]

    for field in ("due_local", "appointment_local"):
        if value.get(field) is not None:
            if not isinstance(value[field], str) or len(value[field]) > 100:
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
            canonical[field] = value[field]
    lead_seconds = value.get("lead_seconds")
    if lead_seconds is not None:
        if isinstance(lead_seconds, bool) or not isinstance(lead_seconds, int):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        if lead_seconds < 300 or lead_seconds > 2592000:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        canonical["lead_seconds"] = lead_seconds
    clear_due = value.get("clear_due", False)
    if not isinstance(clear_due, bool):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    canonical["clear_due"] = clear_due
    explicit_complete = value.get("explicit_complete", False)
    if not isinstance(explicit_complete, bool):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    canonical["explicit_complete"] = explicit_complete

    for field, maximum in (("tag_slug", 50), ("tag_name", 80), ("list_name", 100)):
        field_value = value.get(field)
        if field_value is not None:
            if not isinstance(field_value, str) or not field_value.strip() or len(field_value) > maximum:
                raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
            canonical[field] = field_value.strip()
    course_tag = value.get("course_tag", False)
    if not isinstance(course_tag, bool):
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    canonical["course_tag"] = course_tag
    membership = value.get("membership")
    if membership is not None:
        if not isinstance(membership, str) or membership not in {"assign", "remove"}:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        canonical["membership"] = membership
    if action_kind == "create_and_apply_course_tag" and "tag_name" in canonical:
        name = canonical["tag_name"]
        supplied_slug = canonical.get("tag_slug")
        slug_source = supplied_slug or name
        slug = re.sub(r"[^a-z0-9]+", "-", slug_source.lower()).strip("-")[:50]
        if not slug or len(slug) > 50:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        canonical["tag_slug"] = slug

    if action_kind == "create_task" and "body" not in canonical:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if action_kind == "create_reminder" and "body" not in canonical:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if action_kind == "create_and_apply_course_tag" and "tag_name" in canonical:
        if not canonical["course_tag"]:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if action_kind in {"edit_task", "edit_reminder"} and not canonical["target_keywords"]:
        # An edit can still be ambiguous from a kind-only request, but no match by
        # filters must not create an implicit target.
        pass
    if action_kind in {"edit_task", "edit_reminder"}:
        has_change = any((
            "change_body" in canonical,
            "due_local" in canonical,
            "appointment_local" in canonical,
            "lead_seconds" in canonical,
            canonical["clear_due"],
        ))
        if not has_change:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if action_kind == "complete_task" and not canonical["explicit_complete"]:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    return canonical


validate_mutation_dto = validate_mutation_command


SEARCH_NOTES_FIELDS = {"intent", "phrase"}


def validate_search_notes(value):
    if not isinstance(value, dict) or set(value) != SEARCH_NOTES_FIELDS:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    if value["intent"] != "search_notes":
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    phrase = value["phrase"]
    if not isinstance(phrase, str) or not phrase.strip() or len(phrase) > 2000:
        raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
    return {"intent": "search_notes", "phrase": phrase.strip()}


class LocalChatAdapter:
    def __init__(
        self,
        base_url=OLLAMA_URL,
        model_id=MODEL_ID,
        timeout=REQUEST_TIMEOUT_SECONDS,
        num_gpu=None,
    ):
        self.base_url = base_url.rstrip("/")
        self.model_id = model_id
        self.timeout = timeout
        self.num_gpu = num_gpu

    def runtime_available(self):
        request = urllib.request.Request(
            f"{self.base_url}/api/tags",
            headers={"Accept": "application/json"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=1.5) as response:
                if response.status != 200:
                    return False
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, UnicodeDecodeError):
            return False
        if not isinstance(body, dict) or not isinstance(body.get("models"), list):
            return False
        return any(
            isinstance(model, dict) and model.get("name") == self.model_id
            for model in body["models"]
        )

    def infer(self, current_message, recent_complete_turns):
        messages = [
            {
                "role": "system",
                "content": (
                    "Convert the student's question into exactly one JSON intent matching the "
                    "provided schema. Return no prose. For an ordinary question, use intent=query "
                    "and clarifying_question=null. Use clarify only when the request is genuinely "
                    "ambiguous or incomplete; 'What tasks are due today?' is a complete query. "
                    "Set date_window to today, tomorrow, this_week, next_week, overdue, upcoming, "
                    "or all according to the requested time range. For a task query, set "
                    "task_state to open unless completed tasks or all states are requested, and "
                    "set reminder_state=null. For a reminder query set task_state=null and choose "
                    "reminder_state=scheduled unless another state is requested. For kind=any, "
                    "set both state fields. Put only specific identifying words from the request "
                    "in keywords; omit generic words such as task, reminder, due, and today. "
                    "Use an empty keyword list when no specific identifier was given. Never use "
                    "record content, record IDs, SQL, or arbitrary fields. The application "
                    "retrieves and formats every answer from saved records. For example, "
                    "'What tasks are due today?' means {\"intent\":\"query\",\"kind\":\"task\","
                    "\"date_window\":\"today\",\"task_state\":\"open\",\"reminder_state\":null,"
                    "\"keywords\":[],\"clarifying_question\":null}. Use kind=any only when the "
                    "student asks about both tasks and reminders or uses a genuinely general "
                    "phrase such as 'saved items'; in that case both state fields must be set."
                ),
            }
        ]
        for turn in recent_complete_turns:
            messages.append({"role": "user", "content": turn.user_text[:600]})
            if turn.assistant_text:
                messages.append({"role": "assistant", "content": turn.assistant_text[:600]})
        messages.append({"role": "user", "content": current_message[:2000]})

        options = {"temperature": 0, "num_ctx": 4096}
        if self.num_gpu is not None:
            options["num_gpu"] = self.num_gpu
        payload = {
            "model": self.model_id,
            "messages": messages,
            "stream": False,
            "format": INTENT_SCHEMA,
            "options": options,
            "think": False,
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as error:
            reason = getattr(error, "reason", None)
            if isinstance(reason, TimeoutError):
                raise ChatServiceError(ChatTurn.FailureCode.TIMEOUT)
            raise ChatServiceError(ChatTurn.FailureCode.RUNTIME_UNAVAILABLE)
        except TimeoutError:
            raise ChatServiceError(ChatTurn.FailureCode.TIMEOUT)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)

        if not isinstance(body, dict):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        model_id = body.get("model") or self.model_id
        message = body.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        return validate_intent(parsed), model_id

    def infer_search_notes(self, current_message, recent_complete_turns):
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["intent", "phrase"],
            "properties": {
                "intent": {"type": "string", "enum": ["search_notes"]},
                "phrase": {"type": "string", "minLength": 1, "maxLength": 2000},
            },
        }
        messages = [{
            "role": "system",
            "content": (
                "Convert a request to search saved notes into "
                '{"intent":"search_notes","phrase":"..."}'
                "Return no prose. Search only note bodies; the application performs the lookup."
            ),
        }]
        for turn in recent_complete_turns:
            messages.append({"role": "user", "content": turn.user_text[:600]})
            if turn.assistant_text:
                messages.append({"role": "assistant", "content": turn.assistant_text[:600]})
        messages.append({"role": "user", "content": current_message[:2000]})
        payload = {
            "model": self.model_id,
            "messages": messages,
            "stream": False,
            "format": schema,
            "options": {"temperature": 0, "num_ctx": 4096, **({"num_gpu": self.num_gpu} if self.num_gpu is not None else {})},
            "think": False,
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as error:
            reason = getattr(error, "reason", None)
            if isinstance(reason, TimeoutError):
                raise ChatServiceError(ChatTurn.FailureCode.TIMEOUT)
            raise ChatServiceError(ChatTurn.FailureCode.RUNTIME_UNAVAILABLE)
        except TimeoutError:
            raise ChatServiceError(ChatTurn.FailureCode.TIMEOUT)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        message = body.get("message") if isinstance(body, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        return validate_search_notes(parsed), body.get("model") or self.model_id

    def infer_mutation(self, current_message, recent_complete_turns):
        mutation_schema = MUTATION_COMMAND_SCHEMA
        messages = [{
            "role": "system",
            "content": (
                "Convert the student's task/reminder request into exactly one closed JSON mutation "
                "command. Return no prose and never include IDs, SQL, ORM fields, or executable "
                "calls. Supported action_kind values are create_task, create_reminder, edit_task, "
                "edit_reminder, complete_task, cancel_reminder, and delete_entry. Use target_kind "
                "and target_keywords only for existing-item targets. Story 7 organization "
                "commands are create_note, apply_predefined_tag, create_and_apply_course_tag, "
                "create_list, assign_list, and remove_list. Use body for note content, tag_slug "
                "for exact predefined slugs, tag_name and course_tag=true for course tags, "
                "list_name for list operations, and target fields for existing entries. Use due_local or "
                "appointment_local as a local ISO date-time only when the request states an exact "
                "time. A missing reminder appointment must remain null. Omitted reminder lead is "
                "null and the application will default it to 900 seconds. Set explicit_complete "
                "true only for an explicit task-completion request. For an incomplete organization "
                "request, leave its required field out rather than guessing; the application will ask."
            ),
        }]
        for turn in recent_complete_turns:
            messages.append({"role": "user", "content": turn.user_text[:600]})
            if turn.assistant_text:
                messages.append({"role": "assistant", "content": turn.assistant_text[:600]})
        messages.append({"role": "user", "content": current_message[:2000]})
        payload = {
            "model": self.model_id,
            "messages": messages,
            "stream": False,
            "format": mutation_schema,
            "options": {"temperature": 0, "num_ctx": 4096, **({"num_gpu": self.num_gpu} if self.num_gpu is not None else {})},
            "think": False,
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as error:
            reason = getattr(error, "reason", None)
            if isinstance(reason, TimeoutError):
                raise ChatServiceError(ChatTurn.FailureCode.TIMEOUT)
            raise ChatServiceError(ChatTurn.FailureCode.RUNTIME_UNAVAILABLE)
        except TimeoutError:
            raise ChatServiceError(ChatTurn.FailureCode.TIMEOUT)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        message = body.get("message") if isinstance(body, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            raise ChatServiceError(ChatTurn.FailureCode.INVALID_OUTPUT)
        return validate_mutation_command(parsed), body.get("model") or self.model_id


def recent_completed_context():
    return list(
        ChatTurn.objects.filter(status=ChatTurn.Status.COMPLETE)
        .exclude(assistant_text__isnull=True)
        .order_by("-created_at", "-pk")[:2]
    )[::-1]


def format_grounded_answer(records, intent, timezone_name="UTC"):
    if not records:
        return "I couldn’t find any saved tasks or reminders matching that."

    displayed = records[:20]
    partial = len(records) > len(displayed)
    try:
        local_timezone = ZoneInfo(timezone_name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        local_timezone = ZoneInfo("UTC")
    kinds = {}
    lines = []
    for entry in displayed:
        if entry.kind == entry.Kind.TASK:
            detail = "Task"
            if entry.due_at:
                detail += " · due " + timezone.localtime(entry.due_at, local_timezone).strftime("%Y-%m-%d %I:%M %p")
            if entry.completed_at:
                detail += " · completed"
            lines.append(f"{entry.body} ({detail})")
        else:
            schedule = getattr(entry, "reminder_schedule", None)
            detail = "Reminder"
            if schedule:
                detail += " · " + timezone.localtime(schedule.appointment_at, local_timezone).strftime(
                    "%Y-%m-%d %I:%M %p"
                )
                detail += " · " + schedule.state
            lines.append(f"{entry.body} ({detail})")

    lead = f"From your saved items — {len(displayed)} matching {'item' if len(displayed) == 1 else 'items'}:"
    if partial:
        lead += " This is a partial list."
    return lead + "\n" + "\n".join("- " + line for line in lines)


def format_note_search_answer(records, partial=False):
    if not records:
        return "I couldn’t find any saved notes matching that."
    lead = f"From your saved notes — {len(records)} matching {'note' if len(records) == 1 else 'notes'}:"
    if partial:
        lead += " This is a partial list."
    return lead + "\n" + "\n".join("- " + record.body for record in records)


def parse_local_wall_time(value, timezone_name):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        local_timezone = ZoneInfo(timezone_name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return None
    try:
        wall = datetime.fromisoformat(value.strip()).replace(tzinfo=None)
    except (ValueError, TypeError):
        return None
    unique_utc = set()
    for fold in (0, 1):
        aware = wall.replace(tzinfo=local_timezone, fold=fold)
        roundtrip = aware.astimezone(ZoneInfo("UTC")).astimezone(local_timezone).replace(tzinfo=None)
        if roundtrip == wall:
            unique_utc.add(aware.astimezone(ZoneInfo("UTC")))
    if len(unique_utc) != 1:
        return None
    fold = 0 if wall.replace(tzinfo=local_timezone, fold=0).astimezone(ZoneInfo("UTC")) in unique_utc else 1
    return wall.replace(tzinfo=local_timezone, fold=fold)


def resolve_action_candidates(payload):
    kind = payload.get("target_kind")
    keywords = payload.get("target_keywords", [])
    action_kind = payload["action_kind"]
    if action_kind in {"create_task", "create_reminder"}:
        return []
    if action_kind == "complete_task":
        kind = "task"
    elif action_kind == "cancel_reminder":
        kind = "reminder"
    elif action_kind in {"edit_task", "create_task"}:
        kind = "task"
    elif action_kind in {"edit_reminder", "create_reminder"}:
        kind = "reminder"
    elif action_kind == "delete_entry":
        kind = kind or "entry"
    elif action_kind in {
        "apply_predefined_tag", "create_and_apply_course_tag",
        "assign_list", "remove_list",
    }:
        kind = kind or "entry"

    queryset = Entry.objects.all()
    if kind == "task":
        queryset = queryset.filter(kind=Entry.Kind.TASK)
    elif kind == "reminder":
        queryset = queryset.filter(kind=Entry.Kind.REMINDER)
    elif kind == "note":
        queryset = queryset.filter(kind=Entry.Kind.NOTE)
    for keyword in keywords:
        queryset = queryset.filter(body__icontains=keyword)
    if action_kind == "complete_task":
        queryset = queryset.filter(completed_at__isnull=True)
    return list(queryset.select_related("reminder_schedule").order_by("-created_at", "-pk")[:20])


def format_action_preview(action_kind, payload, target=None, timezone_name="UTC"):
    local_timezone = ZoneInfo(timezone_name or "UTC")
    if action_kind == "create_task":
        text = f"Create task: {payload['body']}"
        if payload.get("due_local"):
            due = parse_local_wall_time(payload["due_local"], timezone_name)
            if due:
                text += "\nDue: " + timezone.localtime(due, local_timezone).strftime("%Y-%m-%d %I:%M %p") + f" ({timezone_name})"
        else:
            text += "\nDue: not set"
        return text
    if action_kind == "create_reminder":
        appointment = parse_local_wall_time(payload.get("appointment_local"), timezone_name)
        lead = payload.get("lead_seconds") or 900
        if not appointment:
            return None
        minutes = lead // 60
        return (
            f"Create reminder: {payload['body']}\n"
            f"Appointment: {timezone.localtime(appointment, local_timezone).strftime('%Y-%m-%d %I:%M %p')} ({timezone_name})\n"
            f"Lead: {minutes} minutes"
        )
    if action_kind == "cancel_reminder" and target:
        schedule = getattr(target, "reminder_schedule", None)
        if not schedule:
            return None
        if schedule.state not in {ReminderSchedule.State.PENDING, ReminderSchedule.State.SENDING}:
            return None
        appointment = timezone.localtime(schedule.appointment_at, local_timezone)
        return f"Cancel reminder schedule: {target.body}\nAppointment: {appointment.strftime('%Y-%m-%d %I:%M %p')} ({timezone_name})\nThe reminder item will be kept."
    if action_kind == "delete_entry" and target:
        return f"Delete {target.get_kind_display().lower()}: {target.body}\nThis deletion cannot be undone."
    if action_kind in {"edit_task", "edit_reminder"} and target:
        before = target.body
        after = payload.get("change_body") or before
        text = f"Edit {target.get_kind_display().lower()}: {before}\nChange to: {after}"
        if action_kind == "edit_task":
            if payload.get("clear_due"):
                text += "\nDue: remove date"
            elif payload.get("due_local"):
                due = parse_local_wall_time(payload["due_local"], timezone_name)
                if due:
                    text += "\nDue: " + timezone.localtime(due, local_timezone).strftime("%Y-%m-%d %I:%M %p") + f" ({timezone_name})"
        else:
            if payload.get("appointment_local"):
                appointment = parse_local_wall_time(payload["appointment_local"], timezone_name)
                if appointment:
                    text += "\nAppointment: " + timezone.localtime(appointment, local_timezone).strftime("%Y-%m-%d %I:%M %p") + f" ({timezone_name})"
                else:
                    return None
            else:
                schedule = getattr(target, "reminder_schedule", None)
                if schedule:
                    text += "\nAppointment: " + timezone.localtime(schedule.appointment_at, local_timezone).strftime("%Y-%m-%d %I:%M %p") + f" ({timezone_name})"
            if payload.get("lead_seconds") is not None:
                text += f"\nLead: {payload['lead_seconds'] // 60} minutes"
            else:
                schedule = getattr(target, "reminder_schedule", None)
                if schedule:
                    text += f"\nLead: {schedule.lead_seconds // 60} minutes"
        return text
    if action_kind == "create_note":
        return f"Create note:\n{payload['body']}"
    if action_kind == "apply_predefined_tag" and target:
        try:
            tag = Tag.objects.get(slug=payload["tag_slug"], scope=Tag.Scope.PREDEFINED)
        except Tag.DoesNotExist:
            return None
        return (
            f"Apply predefined tag: {tag.name}\n"
            f"Item: {target.body}\n"
            "Change: add tag; keep all existing tags"
        )
    if action_kind == "create_and_apply_course_tag" and target:
        name = payload["tag_name"]
        slug = payload.get("tag_slug") or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50]
        if Tag.objects.filter(slug=slug, scope=Tag.Scope.PREDEFINED).exists():
            return None
        tag = Tag.objects.filter(slug=slug).first()
        display = tag.name if tag and tag.scope == Tag.Scope.COURSE else name
        return (
            f"Apply course-specific tag: {display}\n"
            f"Item: {target.body}\n"
            "Change: create/reuse the course tag and keep all existing tags"
        )
    if action_kind == "create_list":
        name = payload["list_name"]
        if OrganizerList.objects.filter(name__iexact=name).exists():
            return None
        return f"Create list: {name}"
    if action_kind == "assign_list" and target:
        if not OrganizerList.objects.filter(name__iexact=payload["list_name"]).exists():
            return None
        current = target.organizer_list.name if target.organizer_list else "No list"
        if current.casefold() == payload["list_name"].casefold():
            return None
        return (
            f"Assign item to list: {payload['list_name']}\n"
            f"Item: {target.body}\n"
            f"Membership: {current} → {payload['list_name']}"
        )
    if action_kind == "remove_list" and target:
        if target.organizer_list is None:
            return None
        current = target.organizer_list.name if target.organizer_list else "No list"
        return f"Remove item from list: {current}\nItem: {target.body}\nMembership: {current} → No list"
    return None


def target_snapshot(entry, target_list=None):
    schedule = getattr(entry, "reminder_schedule", None)
    snapshot = {
        "body": entry.body,
        "kind": entry.kind,
        "due_at": entry.due_at.isoformat() if entry.due_at else None,
        "completed_at": entry.completed_at.isoformat() if entry.completed_at else None,
        "tag_ids": sorted(entry.tags.values_list("pk", flat=True)),
        "organizer_list_id": entry.organizer_list_id,
        "schedule": None if not schedule else {
            "appointment_at": schedule.appointment_at.isoformat(),
            "lead_seconds": schedule.lead_seconds,
            "send_at": schedule.send_at.isoformat(),
            "state": schedule.state,
        },
    }
    if target_list is not None:
        snapshot["target_list"] = {
            "id": target_list.pk,
            "name": target_list.name,
        }
    return snapshot


def snapshot_matches(entry, snapshot, target_list=None):
    current = target_snapshot(entry, target_list)
    if not isinstance(snapshot, dict):
        return False
    core_keys = ("body", "kind", "due_at", "completed_at", "schedule")
    if any(current[key] != snapshot.get(key) for key in core_keys):
        return False
    # Older proposals predate tag/list snapshot fields; preserve their task/reminder
    # safeguards while new organization proposals compare organization state too.
    if "tag_ids" in snapshot and current["tag_ids"] != snapshot["tag_ids"]:
        return False
    if "organizer_list_id" in snapshot and current["organizer_list_id"] != snapshot["organizer_list_id"]:
        return False
    if "target_list" in snapshot and current.get("target_list") != snapshot["target_list"]:
        return False
    return True


def organization_clarification(payload):
    action_kind = payload["action_kind"]
    if action_kind == "create_note" and not payload.get("body"):
        return "What should the note say?"
    if action_kind == "apply_predefined_tag" and not payload.get("tag_slug"):
        return "Which predefined tag would you like to apply?"
    if action_kind == "create_and_apply_course_tag" and not payload.get("tag_name"):
        return "What course-specific tag should I use?"
    if action_kind == "create_list" and not payload.get("list_name"):
        return "What should the new list be called?"
    if action_kind == "assign_list" and not payload.get("list_name"):
        return "Which existing list should I use?"
    return None


def process_chat_turn(turn, timezone_name, adapter=None):
    adapter = adapter or LocalChatAdapter()
    try:
        recent = recent_completed_context()
        text_lower = turn.user_text.lower()
        search_request = bool(re.search(
            r"\b(?:search|find|look for|look through|show|locate|bring up|which)\b"
            r".{0,60}\bnotes?\b|\bnotes?\b.{0,60}\b(?:mention|contain|include)\b",
            text_lower,
        ))
        mutation_request = not search_request and any(
            word in text_lower
            for word in (
                "create ", "add ", "buy ", "remind ", "schedule ", "edit ",
                "change ", "complete ", "finish ", "mark ", "cancel ", "delete ",
                "remove ", "update ", "tag ", "list ", "note ", "task ", "prepare for ", "remember to ",
                "move ", "put ", "place ", "assign ", "i need ", "i have to ", "due ",
            )
        )
        if hasattr(adapter, "infer_search_notes") and search_request:
            search, model_id = adapter.infer_search_notes(turn.user_text, recent)
            records, partial = search_saved_notes(search["phrase"])
            answer = format_note_search_answer(records, partial)
        elif hasattr(adapter, "infer_mutation") and mutation_request:
            mutation, model_id = adapter.infer_mutation(turn.user_text, recent)
            clarification = organization_clarification(mutation)
            if clarification:
                ChatAction.objects.create(
                    source_turn=turn,
                    action_kind=mutation["action_kind"],
                    payload=mutation,
                    status=ChatAction.Status.NEEDS_CLARIFICATION,
                )
                answer = clarification
            elif mutation["action_kind"].startswith("create_") or mutation["action_kind"] in {
                "edit_task", "edit_reminder", "complete_task", "cancel_reminder", "delete_entry",
                "apply_predefined_tag", "create_and_apply_course_tag", "assign_list", "remove_list",
            }:
                candidates = resolve_action_candidates(mutation)
                action = None
                if candidates:
                    action = ChatAction.objects.create(
                        source_turn=turn,
                        action_kind=mutation["action_kind"],
                        payload=mutation,
                        status=(
                            ChatAction.Status.AWAITING_SELECTION
                            if len(candidates) > 1
                            else ChatAction.Status.NEEDS_CLARIFICATION
                        ),
                        candidate_entry_ids=[candidate.pk for candidate in candidates],
                    )
                else:
                    action = ChatAction.objects.create(
                        source_turn=turn,
                        action_kind=mutation["action_kind"],
                        payload=mutation,
                        status=ChatAction.Status.NEEDS_CLARIFICATION,
                    )

                if mutation["action_kind"] == "create_note":
                    action.status = ChatAction.Status.AWAITING_CONFIRMATION
                    action.preview = format_action_preview("create_note", mutation, timezone_name=timezone_name)
                    action.save(update_fields=["status", "preview", "updated_at"])
                    answer = action.preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] == "create_list":
                    preview = format_action_preview("create_list", mutation, timezone_name=timezone_name)
                    if preview is None:
                        action.status = ChatAction.Status.NEEDS_CLARIFICATION
                        action.save(update_fields=["status", "updated_at"])
                        answer = "A list with that name already exists. What different name would you like to use?"
                    else:
                        action.status = ChatAction.Status.AWAITING_CONFIRMATION
                        action.preview = preview
                        action.save(update_fields=["status", "preview", "updated_at"])
                        answer = preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] in {
                    "apply_predefined_tag", "create_and_apply_course_tag",
                    "assign_list", "remove_list",
                }:
                    if not candidates:
                        action.status = ChatAction.Status.FAILED
                        action.completed_at = timezone.now()
                        action.save(update_fields=["status", "completed_at", "updated_at"])
                        answer = "I couldn’t find a saved item matching that request."
                    elif len(candidates) > 1:
                        action.status = ChatAction.Status.AWAITING_SELECTION
                        action.save(update_fields=["status", "updated_at"])
                        answer = "Which item do you mean?\n" + "\n".join(
                            f"{index}. {candidate.body}"
                            for index, candidate in enumerate(candidates, start=1)
                        )
                    else:
                        preview = format_action_preview(
                            mutation["action_kind"], mutation, candidates[0], timezone_name
                        )
                        if preview is None:
                            action.status = ChatAction.Status.FAILED
                            action.completed_at = timezone.now()
                            action.save(update_fields=["status", "completed_at", "updated_at"])
                            answer = "That organization request is invalid or collides with a predefined tag. No write was made."
                        else:
                            action.target_entry = candidates[0]
                            target_list = None
                            if mutation["action_kind"] == "assign_list":
                                target_list = OrganizerList.objects.filter(
                                    name__iexact=mutation["list_name"]
                                ).first()
                            if mutation["action_kind"] == "assign_list" and target_list is None:
                                action.status = ChatAction.Status.FAILED
                                action.completed_at = timezone.now()
                                action.save(update_fields=["status", "completed_at", "updated_at"])
                                answer = "That list is no longer available. No change was made."
                            else:
                                action.target_list = target_list
                                action.target_snapshot = target_snapshot(
                                    candidates[0], target_list
                                )
                                action.status = ChatAction.Status.AWAITING_CONFIRMATION
                                action.preview = preview
                                action.save(update_fields=[
                                    "target_entry", "target_list", "target_snapshot", "status", "preview", "updated_at"
                                ])
                                answer = preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] == "create_task":
                    due = parse_local_wall_time(mutation.get("due_local"), timezone_name)
                    if mutation.get("due_local") and due is None:
                        answer = "That local task time is missing or ambiguous. Please provide a specific unambiguous date and time."
                    else:
                        action.status = ChatAction.Status.AWAITING_CONFIRMATION
                        action.preview = format_action_preview("create_task", mutation, timezone_name=timezone_name)
                        action.save(update_fields=["status", "preview", "updated_at"])
                        answer = action.preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] == "create_reminder":
                    appointment = parse_local_wall_time(mutation.get("appointment_local"), timezone_name)
                    if not appointment:
                        answer = "What specific appointment date and time should this reminder use?"
                    else:
                        action.status = ChatAction.Status.AWAITING_CONFIRMATION
                        action.preview = format_action_preview("create_reminder", mutation, timezone_name=timezone_name)
                        action.save(update_fields=["status", "preview", "updated_at"])
                        answer = action.preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] == "edit_reminder" and mutation.get("appointment_local"):
                    appointment = parse_local_wall_time(mutation["appointment_local"], timezone_name)
                    if appointment is None:
                        action.status = ChatAction.Status.NEEDS_CLARIFICATION
                        action.save(update_fields=["status", "updated_at"])
                        answer = "That local appointment time is missing or ambiguous. Please provide a specific unambiguous date and time."
                    else:
                        if not candidates:
                            action.status = ChatAction.Status.FAILED
                            action.completed_at = timezone.now()
                            action.save(update_fields=["status", "completed_at", "updated_at"])
                            answer = "I couldn’t find a saved reminder matching that request."
                        elif len(candidates) > 1:
                            action.status = ChatAction.Status.AWAITING_SELECTION
                            action.save(update_fields=["status", "updated_at"])
                            answer = "Which reminder do you mean?\n" + "\n".join(
                                f"{index}. {candidate.body}"
                                for index, candidate in enumerate(candidates, start=1)
                            )
                        else:
                            preview = format_action_preview(mutation["action_kind"], mutation, candidates[0], timezone_name)
                            action.target_entry = candidates[0]
                            action.target_snapshot = target_snapshot(candidates[0])
                            action.status = ChatAction.Status.AWAITING_CONFIRMATION
                            action.preview = preview
                            action.save(update_fields=["target_entry", "target_snapshot", "status", "preview", "updated_at"])
                            answer = preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] == "edit_task" and mutation.get("due_local"):
                    due = parse_local_wall_time(mutation["due_local"], timezone_name)
                    if due is None:
                        action.status = ChatAction.Status.NEEDS_CLARIFICATION
                        action.save(update_fields=["status", "updated_at"])
                        answer = "That local task time is missing or ambiguous. Please provide a specific unambiguous date and time."
                    else:
                        if not candidates:
                            action.status = ChatAction.Status.FAILED
                            action.completed_at = timezone.now()
                            action.save(update_fields=["status", "completed_at", "updated_at"])
                            answer = "I couldn’t find a saved task matching that request."
                        elif len(candidates) > 1:
                            action.status = ChatAction.Status.AWAITING_SELECTION
                            action.save(update_fields=["status", "updated_at"])
                            answer = "Which task do you mean?\n" + "\n".join(
                                f"{index}. {candidate.body}"
                                for index, candidate in enumerate(candidates, start=1)
                            )
                        else:
                            preview = format_action_preview(mutation["action_kind"], mutation, candidates[0], timezone_name)
                            action.target_entry = candidates[0]
                            action.target_snapshot = target_snapshot(candidates[0])
                            action.status = ChatAction.Status.AWAITING_CONFIRMATION
                            action.preview = preview
                            action.save(update_fields=["target_entry", "target_snapshot", "status", "preview", "updated_at"])
                            answer = preview + "\n\nReview this change, then choose Confirm or Cancel."
                elif mutation["action_kind"] == "complete_task":
                    if not candidates:
                        answer = "I couldn’t find an incomplete task matching that request."
                        action.status = ChatAction.Status.FAILED
                        action.completed_at = timezone.now()
                        action.save(update_fields=["status", "completed_at", "updated_at"])
                    elif len(candidates) == 1:
                        action.target_entry = candidates[0]
                        action.target_snapshot = target_snapshot(candidates[0])
                        action.save(update_fields=["target_entry", "target_snapshot", "updated_at"])
                        with transaction.atomic():
                            current = Entry.objects.select_for_update().select_related("reminder_schedule").get(pk=candidates[0].pk)
                            if snapshot_matches(current, action.target_snapshot) and current.kind == Entry.Kind.TASK and current.completed_at is None:
                                current.completed_at = timezone.now()
                                current.save(update_fields=["completed_at", "updated_at"])
                                action.status = ChatAction.Status.APPLIED
                                action.completed_at = timezone.now()
                                action.save(update_fields=["status", "completed_at", "updated_at"])
                                answer = f"Completed task: {current.body}"
                            else:
                                action.status = ChatAction.Status.FAILED
                                action.completed_at = timezone.now()
                                action.save(update_fields=["status", "completed_at", "updated_at"])
                                answer = "That task changed or is no longer incomplete. Please request it again."
                    else:
                        answer = "Which task do you mean?\n" + "\n".join(
                            f"{index}. {candidate.body}"
                            for index, candidate in enumerate(candidates, start=1)
                        )
                else:
                    if not candidates:
                        answer = "I couldn’t find a saved item matching that request."
                        action.status = ChatAction.Status.FAILED
                        action.completed_at = timezone.now()
                        action.save(update_fields=["status", "completed_at", "updated_at"])
                    elif len(candidates) > 1:
                        action.status = ChatAction.Status.AWAITING_SELECTION
                        action.save(update_fields=["status", "updated_at"])
                        answer = "Which item do you mean?\n" + "\n".join(
                            f"{index}. {candidate.body}"
                            for index, candidate in enumerate(candidates, start=1)
                        )
                    else:
                        action.target_entry = candidates[0]
                        action.target_snapshot = target_snapshot(candidates[0])
                        preview = format_action_preview(mutation["action_kind"], mutation, candidates[0], timezone_name)
                        if not preview:
                            action.status = ChatAction.Status.FAILED
                            action.completed_at = timezone.now()
                            answer = "That reminder is already terminal or cancelled; no schedule change was made."
                            action.save(update_fields=["status", "completed_at", "updated_at"])
                        else:
                            action.status = ChatAction.Status.AWAITING_CONFIRMATION
                            action.preview = preview
                            action.save(update_fields=["target_entry", "target_snapshot", "status", "preview", "updated_at"])
                            answer = preview + "\n\nReview this change, then choose Confirm or Cancel."
        else:
            intent, model_id = adapter.infer(turn.user_text, recent)
            if intent["intent"] == "clarify":
                answer = intent["clarifying_question"]
            elif intent["intent"] == "unsupported":
                answer = "I can answer questions only about saved tasks and reminders. I can’t change saved items."
            else:
                records = retrieve_chat_records(intent, timezone_name=timezone_name)
                answer = format_grounded_answer(records, intent, timezone_name=timezone_name)

        turn.status = ChatTurn.Status.COMPLETE
        turn.assistant_text = answer
        turn.model_id = model_id[:100]
        turn.completed_at = timezone.now()
        turn.save(update_fields=["status", "assistant_text", "model_id", "completed_at"])
        return turn
    except ChatServiceError as error:
        turn.status = ChatTurn.Status.FAILED
        turn.failure_code = error.failure_code
        turn.completed_at = timezone.now()
        turn.save(update_fields=["status", "failure_code", "completed_at"])
        return turn
