from datetime import timedelta
from threading import Barrier
from unittest.mock import Mock, patch

from django.test import TestCase
from django.utils import timezone as django_timezone

from organizer.models import Entry, PushSubscription, ReminderSchedule
from organizer.services.dispatch import (
    _claim_due,
    _deliver,
    dispatch_due,
    recover_abandoned_claims,
)
from organizer.services.web_push import (
    ExpiredSubscription,
    PermanentPushError,
    TransientPushError,
)


class DispatchTests(TestCase):
    def setUp(self):
        self.now = django_timezone.now()
        self.entry = Entry.objects.create(body="Visit the clinic", kind=Entry.Kind.REMINDER)
        self.schedule = ReminderSchedule.objects.create(
            entry=self.entry,
            appointment_at=self.now + timedelta(minutes=10),
            lead_seconds=300,
            send_at=self.now - timedelta(seconds=2),
        )
        self.subscription = PushSubscription.objects.create(
            endpoint="https://push.example.test/subscription",
            p256dh="public-key",
            auth="secret",
        )

    def test_claim_is_atomic_and_only_claims_due_pending_schedules(self):
        claimed = _claim_due(self.now)
        self.assertEqual(claimed, [self.schedule.pk])
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.SENDING)
        self.assertEqual(_claim_due(self.now), [])

    def test_due_schedules_are_dispatched_concurrently(self):
        second_entry = Entry.objects.create(
            body="Pick up the prescription",
            kind=Entry.Kind.REMINDER,
        )
        second_schedule = ReminderSchedule.objects.create(
            entry=second_entry,
            appointment_at=self.now + timedelta(minutes=10),
            lead_seconds=300,
            send_at=self.schedule.send_at,
        )
        barrier = Barrier(2)

        def wait_for_peer(schedule_id):
            barrier.wait(timeout=2)

        with patch(
            "organizer.services.dispatch._deliver",
            side_effect=wait_for_peer,
        ) as deliver:
            dispatch_due(now=self.now)

        self.assertCountEqual(
            [call.args[0] for call in deliver.call_args_list],
            [self.schedule.pk, second_schedule.pk],
        )

    def test_accepted_push_records_evidence_and_does_not_duplicate(self):
        accepted_at = self.now + timedelta(seconds=4)
        sender = Mock(return_value=accepted_at)
        _claim_due()
        _deliver(self.schedule.pk, sender=sender)
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.ACCEPTED)
        self.assertEqual(self.schedule.accepted_at, accepted_at)
        self.assertTrue(self.schedule.eligible_at_dispatch)
        sender.assert_called_once()
        self.assertEqual(_claim_due(), [])

    def test_transient_failures_retry_with_required_delays(self):
        accepted_at = self.now + timedelta(seconds=30)
        sender = Mock()
        sender.side_effect = [
            TransientPushError("temporary"),
            TransientPushError("temporary"),
            TransientPushError("temporary"),
            accepted_at,
        ]
        sleeps = []
        _claim_due()
        _deliver(
            self.schedule.pk,
            now_provider=lambda: self.now,
            sleep=sleeps.append,
            sender=sender,
        )
        self.schedule.refresh_from_db()
        self.assertEqual(sleeps, [3, 6, 12])
        self.assertEqual(self.schedule.state, ReminderSchedule.State.ACCEPTED)
        self.assertEqual(sender.call_count, 4)
        self.assertTrue(all(call.kwargs["timeout"] == 5 for call in sender.call_args_list))

    def test_retry_that_would_cross_deadline_marks_schedule_missed(self):
        clock = [self.now]
        self.schedule.send_at = self.now - timedelta(seconds=50)
        self.schedule.save()
        sender = Mock(side_effect=TransientPushError("temporary"))
        sleeps = []

        def advance_clock(delay):
            sleeps.append(delay)
            clock[0] += timedelta(seconds=delay)

        _claim_due(now=self.now)
        _deliver(
            self.schedule.pk,
            now_provider=lambda: clock[0],
            sleep=advance_clock,
            sender=sender,
        )

        self.schedule.refresh_from_db()
        self.assertEqual(sleeps, [3, 6])
        self.assertEqual(sender.call_count, 3)
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)

    def test_provider_acceptance_after_deadline_is_missed(self):
        _claim_due()
        accepted_late = self.schedule.send_at + timedelta(seconds=61)
        _deliver(self.schedule.pk, sender=Mock(return_value=accepted_late))
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)
        self.assertIsNone(self.schedule.accepted_at)

    def test_cancelled_schedule_is_not_sent_after_claim(self):
        _claim_due()
        self.schedule.state = ReminderSchedule.State.CANCELLED
        self.schedule.save()
        sender = Mock()
        _deliver(self.schedule.pk, sender=sender)
        sender.assert_not_called()

    def test_expired_subscription_is_disabled_and_schedule_missed(self):
        _claim_due()
        _deliver(
            self.schedule.pk,
            sender=Mock(side_effect=ExpiredSubscription("gone")),
        )
        self.schedule.refresh_from_db()
        self.subscription.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)
        self.assertFalse(self.subscription.enabled)
        self.assertTrue(self.schedule.last_error)
        settings = self.client.get("/settings/notifications/")
        self.assertContains(settings, "A previous notification subscription is unavailable")

    def test_permanent_delivery_failure_marks_schedule_missed(self):
        _claim_due()
        _deliver(
            self.schedule.pk,
            sender=Mock(side_effect=PermanentPushError("provider rejected request")),
        )
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)

    def test_worker_resume_marks_old_due_schedules_missed(self):
        recover_abandoned_claims(now=self.now + timedelta(seconds=61))
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)
        self.assertFalse(self.schedule.accepted_at)

    def test_opening_inbox_marks_abandoned_sending_schedule_missed(self):
        self.schedule.state = ReminderSchedule.State.SENDING
        self.schedule.send_at = self.now - timedelta(seconds=61)
        self.schedule.claimed_at = self.now - timedelta(seconds=30)
        self.schedule.save()

        self.client.get("/inbox/")

        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)
        self.assertIsNone(self.schedule.claimed_at)

    def test_recovered_recent_claim_returns_to_pending(self):
        self.schedule.state = ReminderSchedule.State.SENDING
        self.schedule.save()
        recover_abandoned_claims(now=self.now + timedelta(seconds=20))
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.PENDING)

    def test_late_schedule_is_never_sent(self):
        self.schedule.send_at = self.now - timedelta(seconds=61)
        self.schedule.save()
        sender = Mock()
        dispatch_due()
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)
        sender.assert_not_called()
        self.assertContains(
            self.client.get("/inbox/"),
            "This reminder was missed; it remains here and no stale notification will be sent.",
        )

    def test_no_enabled_subscription_is_missed(self):
        self.subscription.enabled = False
        self.subscription.save()
        _claim_due()
        _deliver(self.schedule.pk)
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.state, ReminderSchedule.State.MISSED)
