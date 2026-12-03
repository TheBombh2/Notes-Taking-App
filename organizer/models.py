from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Entry(models.Model):
    class Kind(models.TextChoices):
        NOTE = "note", "Note"
        TASK = "task", "Task"
        REMINDER = "reminder", "Reminder"

    body = models.TextField()
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.NOTE)
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.body[:80]


class ReminderSchedule(models.Model):
    class State(models.TextChoices):
        PENDING = "pending", "Pending"
        SENDING = "sending", "Sending"
        ACCEPTED = "accepted", "Accepted by push service"
        MISSED = "missed", "Missed"
        CANCELLED = "cancelled", "Cancelled"

    entry = models.OneToOneField(
        Entry, on_delete=models.CASCADE, related_name="reminder_schedule"
    )
    appointment_at = models.DateTimeField()
    lead_seconds = models.PositiveIntegerField(
        validators=[MinValueValidator(300), MaxValueValidator(2_592_000)]
    )
    send_at = models.DateTimeField(db_index=True)
    state = models.CharField(
        max_length=12, choices=State.choices, default=State.PENDING, db_index=True
    )
    attempt_count = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    claimed_at = models.DateTimeField(null=True, blank=True)
    eligible_at_dispatch = models.BooleanField(default=False)
    last_error = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(lead_seconds__gte=300)
                & models.Q(lead_seconds__lte=2_592_000),
                name="reminder_lead_within_bounds",
            )
        ]


class PushSubscription(models.Model):
    endpoint = models.URLField(max_length=2048, unique=True)
    p256dh = models.CharField(max_length=512)
    auth = models.CharField(max_length=256)
    user_agent = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    enabled = models.BooleanField(default=True, db_index=True)
    disabled_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Push subscription {self.pk}"
