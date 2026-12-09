import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.db import close_old_connections, transaction
from django.utils import timezone

from organizer.models import PushSubscription, ReminderSchedule
from organizer.services.reminders import DELIVERY_WINDOW_SECONDS
from organizer.services.web_push import (
    ExpiredSubscription,
    PermanentPushError,
    TransientPushError,
    send_push,
)

RETRY_DELAYS = (3, 6, 12)
MAX_CONCURRENT_DELIVERIES = 50


def recover_abandoned_claims(now=None):
    now = now or timezone.now()
    cutoff = now - timedelta(seconds=DELIVERY_WINDOW_SECONDS)
    ReminderSchedule.objects.filter(
        state=ReminderSchedule.State.PENDING, send_at__lte=cutoff
    ).update(
        state=ReminderSchedule.State.MISSED,
        claimed_at=None,
        next_attempt_at=None,
        last_error="Reminder window elapsed before dispatch.",
    )
    ReminderSchedule.objects.filter(
        state=ReminderSchedule.State.SENDING, send_at__lte=cutoff
    ).update(
        state=ReminderSchedule.State.MISSED,
        claimed_at=None,
        last_error="Reminder window elapsed while dispatch was interrupted.",
    )
    ReminderSchedule.objects.filter(
        state=ReminderSchedule.State.SENDING, send_at__gt=cutoff
    ).update(
        state=ReminderSchedule.State.PENDING,
        claimed_at=None,
        next_attempt_at=now,
        last_error="Dispatch interrupted; retrying.",
    )


def _claim_due(now=None):
    now = now or timezone.now()
    deadline = now - timedelta(seconds=DELIVERY_WINDOW_SECONDS)
    claimed = []
    with transaction.atomic():
        due_ids = list(
            ReminderSchedule.objects.filter(
                state=ReminderSchedule.State.PENDING,
                send_at__lte=now,
                send_at__gt=deadline,
            )
            .filter(models_next_attempt_due(now))
            .order_by("send_at")
            .values_list("pk", flat=True)[:MAX_CONCURRENT_DELIVERIES]
        )
        for schedule_id in due_ids:
            updated = ReminderSchedule.objects.filter(
                pk=schedule_id, state=ReminderSchedule.State.PENDING
            ).update(
                state=ReminderSchedule.State.SENDING,
                claimed_at=now,
            )
            if updated:
                claimed.append(schedule_id)
        ReminderSchedule.objects.filter(
            state=ReminderSchedule.State.PENDING, send_at__lte=deadline
        ).update(
            state=ReminderSchedule.State.MISSED,
            last_error="Reminder window elapsed before dispatch.",
            next_attempt_at=None,
        )
    return claimed


def models_next_attempt_due(now):
    from django.db.models import Q

    return Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=now)


def _mark_missed(schedule_id, reason):
    ReminderSchedule.objects.filter(
        pk=schedule_id, state=ReminderSchedule.State.SENDING
    ).update(
        state=ReminderSchedule.State.MISSED,
        claimed_at=None,
        next_attempt_at=None,
        last_error=reason[:300],
    )


def _deliver(schedule_id, now_provider=timezone.now, sleep=time.sleep, sender=send_push):
    for attempt in range(4):
        schedule = ReminderSchedule.objects.select_related("entry").filter(pk=schedule_id).first()
        if schedule is None or schedule.state != ReminderSchedule.State.SENDING:
            return
        if now_provider() > schedule.send_at + timedelta(seconds=DELIVERY_WINDOW_SECONDS):
            _mark_missed(schedule_id, "Reminder window elapsed before provider acceptance.")
            return
        subscriptions = list(PushSubscription.objects.filter(enabled=True))
        if not subscriptions:
            _mark_missed(schedule_id, "No enabled browser notification subscription.")
            return
        schedule.attempt_count += 1
        schedule.eligible_at_dispatch = True
        schedule.save(update_fields=["attempt_count", "eligible_at_dispatch", "updated_at"])
        transient_error = None
        permanent_error = None
        for subscription in subscriptions:
            if not ReminderSchedule.objects.filter(
                pk=schedule_id, state=ReminderSchedule.State.SENDING
            ).exists():
                return
            try:
                accepted_at = sender(subscription, schedule, timeout=5)
            except ExpiredSubscription:
                subscription.enabled = False
                subscription.disabled_at = now_provider()
                subscription.save(update_fields=["enabled", "disabled_at"])
            except PermanentPushError as error:
                permanent_error = error
            except TransientPushError as error:
                transient_error = error
            else:
                if accepted_at > schedule.send_at + timedelta(
                    seconds=DELIVERY_WINDOW_SECONDS
                ):
                    _mark_missed(
                        schedule_id,
                        "Provider acceptance occurred after the 60-second delivery window.",
                    )
                    return
                ReminderSchedule.objects.filter(
                    pk=schedule_id, state=ReminderSchedule.State.SENDING
                ).update(
                    state=ReminderSchedule.State.ACCEPTED,
                    accepted_at=accepted_at,
                    claimed_at=None,
                    next_attempt_at=None,
                    last_error="",
                )
                return
        if not PushSubscription.objects.filter(enabled=True).exists():
            ReminderSchedule.objects.filter(
                pk=schedule_id, state=ReminderSchedule.State.SENDING
            ).update(eligible_at_dispatch=False)
            _mark_missed(schedule_id, "Browser notification subscription expired.")
            return
        if not transient_error:
            _mark_missed(
                schedule_id,
                str(permanent_error or "Push was not accepted."),
            )
            return
        if attempt == 3 or now_provider() >= schedule.send_at + timedelta(
            seconds=DELIVERY_WINDOW_SECONDS
        ):
            _mark_missed(schedule_id, str(transient_error))
            return
        delay = RETRY_DELAYS[attempt]
        if now_provider() + timedelta(seconds=delay) >= schedule.send_at + timedelta(
            seconds=DELIVERY_WINDOW_SECONDS
        ):
            _mark_missed(schedule_id, "Retry would exceed the 60-second delivery window.")
            return
        ReminderSchedule.objects.filter(
            pk=schedule_id, state=ReminderSchedule.State.SENDING
        ).update(
            attempt_count=attempt + 1,
            next_attempt_at=now_provider() + timedelta(seconds=delay),
            last_error=str(transient_error)[:300],
        )
        sleep(delay)


def dispatch_due(now=None):
    schedule_ids = _claim_due(now)
    if not schedule_ids:
        return

    def deliver(schedule_id):
        close_old_connections()
        try:
            _deliver(schedule_id)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(
        max_workers=min(len(schedule_ids), MAX_CONCURRENT_DELIVERIES)
    ) as executor:
        futures = [
            executor.submit(deliver, schedule_id)
            for schedule_id in schedule_ids
        ]
        for future in futures:
            future.result()
