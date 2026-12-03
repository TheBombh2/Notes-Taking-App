from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from organizer.models import Entry, ReminderSchedule

MIN_LEAD_SECONDS = 300
MAX_LEAD_SECONDS = 2_592_000
DELIVERY_WINDOW_SECONDS = 60


def reconcile_schedule(entry, appointment_at=None, lead_seconds=None, now=None):
    """Create, update, or cancel the sole schedule for an entry."""
    now = now or timezone.now()
    with transaction.atomic():
        existing = ReminderSchedule.objects.select_for_update().filter(entry=entry).first()
        if entry.kind != Entry.Kind.REMINDER or appointment_at is None or lead_seconds is None:
            if existing and existing.state in (
                ReminderSchedule.State.PENDING,
                ReminderSchedule.State.SENDING,
            ):
                existing.state = ReminderSchedule.State.CANCELLED
                existing.next_attempt_at = None
                existing.claimed_at = None
                existing.save(
                    update_fields=[
                        "state",
                        "next_attempt_at",
                        "claimed_at",
                        "updated_at",
                    ]
                )
            return existing

        if not MIN_LEAD_SECONDS <= int(lead_seconds) <= MAX_LEAD_SECONDS:
            raise ValueError("Lead time must be between 5 minutes and 30 days.")
        lead_seconds = int(lead_seconds)
        send_at = appointment_at - timedelta(seconds=lead_seconds)
        if (
            existing
            and existing.state != ReminderSchedule.State.CANCELLED
            and existing.appointment_at == appointment_at
            and existing.lead_seconds == lead_seconds
        ):
            return existing

        state = (
            ReminderSchedule.State.PENDING
            if send_at > now
            else ReminderSchedule.State.MISSED
        )
        if existing:
            existing.appointment_at = appointment_at
            existing.lead_seconds = lead_seconds
            existing.send_at = send_at
            existing.state = state
            existing.attempt_count = 0
            existing.next_attempt_at = None
            existing.accepted_at = None
            existing.claimed_at = None
            existing.eligible_at_dispatch = False
            existing.last_error = ""
            existing.save()
            return existing
        return ReminderSchedule.objects.create(
            entry=entry,
            appointment_at=appointment_at,
            lead_seconds=lead_seconds,
            send_at=send_at,
            state=state,
        )


def cancel_schedule(entry):
    return reconcile_schedule(entry)
