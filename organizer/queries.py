from datetime import datetime, time, timedelta, timezone as datetime_timezone

from django.utils import timezone
from django.db.models import Q
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from organizer.models import Entry, OrganizerList


def search_saved_notes(phrase, limit=20):
    """Search saved note bodies only and never search or return mutation targets."""
    if not isinstance(phrase, str) or not phrase.strip():
        return [], False
    result_limit = max(1, min(limit, 20))
    matches = list(
        Entry.objects.filter(
            kind=Entry.Kind.NOTE,
            body__icontains=phrase.strip(),
        )
        .select_related("organizer_list")
        .prefetch_related("tags")
        .order_by("-created_at", "-pk")[:result_limit + 1]
    )
    return matches[:result_limit], len(matches) > result_limit


def inbox_entries(tag_ids=None):
    entries = (
        Entry.objects.select_related("reminder_schedule", "organizer_list")
        .prefetch_related("tags")
    )
    if tag_ids:
        entries = entries.filter(tags__in=tag_ids).distinct()
    return entries.order_by("-created_at", "-pk")


def list_entries(organizer_list: OrganizerList):
    return (
        Entry.objects.filter(organizer_list=organizer_list)
        .select_related("reminder_schedule", "organizer_list")
        .prefetch_related("tags")
        .order_by("-created_at", "-pk")
    )


ACTIVE_REMINDER_STATES = ["pending", "sending", "accepted", "missed"]


def device_local_day_bounds(now=None, timezone_name="UTC"):
    now = now or timezone.now()
    try:
        local_timezone = ZoneInfo(timezone_name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        local_timezone = ZoneInfo("UTC")
    local_now = now.astimezone(local_timezone)
    today = datetime.combine(local_now.date(), time.min, tzinfo=local_timezone)
    tomorrow = datetime.combine(
        local_now.date() + timedelta(days=1), time.min, tzinfo=local_timezone
    )
    return (
        today.astimezone(datetime_timezone.utc),
        tomorrow.astimezone(datetime_timezone.utc),
    )


def today_entries(now=None, timezone_name="UTC"):
    today_start, tomorrow_start = device_local_day_bounds(now, timezone_name)
    tasks = Entry.objects.filter(
        kind=Entry.Kind.TASK,
        completed_at__isnull=True,
    ).filter(Q(due_at__isnull=True) | Q(due_at__lt=tomorrow_start))
    active_reminders = Entry.objects.filter(
        kind=Entry.Kind.REMINDER,
        reminder_schedule__appointment_at__gte=today_start,
        reminder_schedule__appointment_at__lt=tomorrow_start,
        reminder_schedule__state__in=ACTIVE_REMINDER_STATES,
    ).select_related("reminder_schedule")
    reminder_ids = list(active_reminders.values_list("pk", flat=True))
    return (
        tasks | Entry.objects.filter(pk__in=reminder_ids)
    ).select_related("reminder_schedule", "organizer_list").prefetch_related("tags")


def upcoming_entries(now=None, timezone_name="UTC"):
    _, tomorrow_start = device_local_day_bounds(now, timezone_name)
    tasks = Entry.objects.filter(
        kind=Entry.Kind.TASK,
        completed_at__isnull=True,
        due_at__gte=tomorrow_start,
    )
    reminders = Entry.objects.filter(
        kind=Entry.Kind.REMINDER,
        reminder_schedule__appointment_at__gte=tomorrow_start,
        reminder_schedule__state__in=ACTIVE_REMINDER_STATES,
    ).select_related("reminder_schedule")
    task_ids = list(tasks.values_list("pk", flat=True))
    reminder_ids = list(reminders.values_list("pk", flat=True))
    return (
        Entry.objects.filter(pk__in=task_ids + reminder_ids)
        .select_related("reminder_schedule", "organizer_list")
        .prefetch_related("tags")
    )


def today_upcoming_entries(now=None, timezone_name="UTC"):
    return (
        today_entries(now, timezone_name),
        upcoming_entries(now, timezone_name),
    )


def chat_calendar_bounds(date_window, now=None, timezone_name="UTC"):
    now = now or timezone.now()
    try:
        local_timezone = ZoneInfo(timezone_name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        local_timezone = ZoneInfo("UTC")
    local_now = now.astimezone(local_timezone)
    today = datetime.combine(local_now.date(), time.min, tzinfo=local_timezone)
    tomorrow = today + timedelta(days=1)

    if date_window == "today":
        return today.astimezone(datetime_timezone.utc), tomorrow.astimezone(datetime_timezone.utc)
    if date_window == "tomorrow":
        return tomorrow.astimezone(datetime_timezone.utc), (tomorrow + timedelta(days=1)).astimezone(datetime_timezone.utc)
    if date_window in {"this_week", "next_week"}:
        week_start = today - timedelta(days=today.weekday())
        if date_window == "next_week":
            week_start += timedelta(days=7)
        week_end = week_start + timedelta(days=7)
        return week_start.astimezone(datetime_timezone.utc), week_end.astimezone(datetime_timezone.utc)
    if date_window == "upcoming":
        return now, None
    if date_window == "overdue":
        return None, now
    return None, None


def retrieve_chat_records(intent, timezone_name="UTC", now=None):
    kind = intent["kind"]
    date_window = intent["date_window"]
    task_state = intent["task_state"]
    reminder_state = intent["reminder_state"]
    keywords = intent["keywords"]
    window_start, window_end = chat_calendar_bounds(date_window, now=now, timezone_name=timezone_name)

    record_ids = set()
    if kind in {"task", "any"}:
        tasks = Entry.objects.filter(kind=Entry.Kind.TASK)
        if task_state == "open":
            tasks = tasks.filter(completed_at__isnull=True)
        elif task_state == "completed":
            tasks = tasks.filter(completed_at__isnull=False)
        if date_window in {"today", "tomorrow", "this_week", "next_week"}:
            tasks = tasks.filter(due_at__gte=window_start, due_at__lt=window_end)
        elif date_window == "overdue":
            tasks = tasks.filter(completed_at__isnull=True, due_at__isnull=False, due_at__lt=window_end)
        elif date_window == "upcoming":
            tasks = tasks.filter(due_at__isnull=False, due_at__gte=window_start)
        for keyword in keywords:
            tasks = tasks.filter(body__icontains=keyword)
        record_ids.update(tasks.values_list("pk", flat=True))

    if kind in {"reminder", "any"}:
        reminders = Entry.objects.filter(kind=Entry.Kind.REMINDER).select_related("reminder_schedule")
        if reminder_state == "scheduled":
            reminders = reminders.filter(
                reminder_schedule__state__in=[
                    "pending", "sending", "accepted",
                ]
            )
        elif reminder_state == "missed":
            reminders = reminders.filter(reminder_schedule__state="missed")
        elif reminder_state == "cancelled":
            reminders = reminders.filter(reminder_schedule__state="cancelled")

        if date_window in {"today", "tomorrow", "this_week", "next_week"}:
            reminders = reminders.filter(
                reminder_schedule__appointment_at__gte=window_start,
                reminder_schedule__appointment_at__lt=window_end,
            )
        elif date_window == "overdue":
            reminders = reminders.filter(reminder_schedule__appointment_at__lt=window_end)
        elif date_window == "upcoming":
            reminders = reminders.filter(reminder_schedule__appointment_at__gte=window_start)
        for keyword in keywords:
            reminders = reminders.filter(body__icontains=keyword)
        record_ids.update(reminders.values_list("pk", flat=True))

    return list(
        Entry.objects.filter(pk__in=record_ids)
        .select_related("reminder_schedule", "organizer_list")
        .prefetch_related("tags")
        .order_by("-created_at", "-pk")[:21]
    )
