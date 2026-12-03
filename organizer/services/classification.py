import re

from organizer.models import Entry


REMINDER_CUES = ("remind me", "don't let me forget", "dont let me forget", "reminder:")
TASK_VERBS = (
    "call",
    "email",
    "finish",
    "submit",
    "study",
    "prepare",
    "buy",
    "read",
    "review",
    "pay",
    "schedule",
    "complete",
    "write",
)


def suggest_kind(text):
    normalized = text.strip().casefold()
    if any(cue in normalized for cue in REMINDER_CUES):
        return Entry.Kind.REMINDER
    if normalized.startswith("todo:") or normalized.startswith("[ ]"):
        return Entry.Kind.TASK
    first_word = re.match(r"^([a-z]+)\b", normalized)
    if first_word and first_word.group(1) in TASK_VERBS:
        return Entry.Kind.TASK
    return Entry.Kind.NOTE
