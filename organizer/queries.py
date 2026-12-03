from django.utils import timezone

from organizer.models import Entry


def inbox_entries():
    return Entry.objects.select_related("reminder_schedule").order_by("-created_at", "-pk")


def today_upcoming_entries(now=None):
    now = now or timezone.now()
    entries = Entry.objects.filter(kind=Entry.Kind.REMINDER).select_related(
        "reminder_schedule"
    )
    return entries.filter(
        reminder_schedule__appointment_at__gte=now,
        reminder_schedule__state__in=["pending", "sending", "accepted"],
    ).order_by("reminder_schedule__appointment_at")
