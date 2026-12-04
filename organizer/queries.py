from datetime import datetime, time, timedelta, timezone as datetime_timezone

from django.utils import timezone
from django.db.models import Q
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from organizer.models import Entry, OrganizerList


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
