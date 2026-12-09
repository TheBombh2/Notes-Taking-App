import json
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone

from organizer.models import ChatTurn
from organizer.queries import retrieve_chat_records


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


def process_chat_turn(turn, timezone_name, adapter=None):
    adapter = adapter or LocalChatAdapter()
    try:
        intent, model_id = adapter.infer(
            turn.user_text,
            recent_completed_context(),
        )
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
